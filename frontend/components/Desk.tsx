"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  ApiError, createJob, deleteJob, getHealth, getJob,
  type Format, type Health, type Job, type JobRequest, type Problem,
} from "@/lib/api";
import { errorMessage } from "@/lib/copy";
import { Board, GhostBoard } from "./Board";
import { Logo } from "./Logo";
import { Progress } from "./Progress";
import { Reader } from "./Reader";
import { RequestForm } from "./RequestForm";

const POLL_MS = 1500;
const MAX_POLL_FAILURES = 3;
const DEFAULT_FORMATS: Format[] = ["notes", "quiz", "slides"];
const unexpected: Problem = { title: "Unexpected error", status: 0, code: "internal_error", retryable: false };

const asApiError = (e: unknown) => (e instanceof ApiError ? e : new ApiError(unexpected));

function urlParam(name: string): string | null {
  return typeof window === "undefined" ? null : new URLSearchParams(window.location.search).get(name);
}

function setUrl(job: string | null, tab: string | null) {
  const params = new URLSearchParams();
  if (job) params.set("job", job);
  if (job && tab) params.set("tab", tab);
  const query = params.toString();
  window.history.replaceState(null, "", query ? `?${query}` : window.location.pathname);
}

export function Desk() {
  const [health, setHealth] = useState<Health | null>(null);
  const [selected, setSelected] = useState<Format[]>(DEFAULT_FORMATS);
  // Read once from the URL so a reload resumes the same edition. It is never rendered directly, so server and client markup match.
  const [jobId, setJobId] = useState<string | null>(() => urlParam("job"));
  const [job, setJob] = useState<Job | null>(null);
  const [tab, setTab] = useState<Format | null>(() => urlParam("tab") as Format | null);
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState<ApiError | null>(null);
  const [pollError, setPollError] = useState<ApiError | null>(null);
  const [pollKey, setPollKey] = useState(0);
  const [cancelling, setCancelling] = useState(false);
  const [confirmDiscard, setConfirmDiscard] = useState(false);
  const [lastRequest, setLastRequest] = useState<JobRequest | null>(null);

  useEffect(() => {
    const ctl = new AbortController();
    getHealth(ctl.signal).then(setHealth, () => undefined);
    return () => ctl.abort();
  }, []);

  useEffect(() => {
    if (!jobId) return;
    const ctl = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let failures = 0;
    const tick = async () => {
      try {
        const next = await getJob(jobId, ctl.signal);
        failures = 0;
        setJob(next);
        setPollError(null);
        if (next.status === "completed" || next.status === "failed" || next.status === "cancelled") {
          setCancelling(false);
          return;
        }
      } catch (e) {
        if (ctl.signal.aborted) return;
        const error = asApiError(e);
        failures += 1;
        if (error.code === "not_found" || failures >= MAX_POLL_FAILURES) {
          setPollError(error);
          return;
        }
      }
      timer = setTimeout(tick, POLL_MS);
    };
    void tick();
    return () => {
      ctl.abort();
      clearTimeout(timer);
    };
  }, [jobId, pollKey]);

  async function start(request: JobRequest) {
    setSubmitting(true);
    setSubmitError(null);
    setLastRequest(request);
    try {
      const created = await createJob(request);
      setJob(created);
      setJobId(created.job_id);
      setTab(null);
      setPollError(null);
      setUrl(created.job_id, null);
    } catch (e) {
      setSubmitError(asApiError(e));
    } finally {
      setSubmitting(false);
    }
  }

  function reset() {
    setJob(null);
    setJobId(null);
    setTab(null);
    setPollError(null);
    setSubmitError(null);
    setConfirmDiscard(false);
    setUrl(null, null);
  }

  async function cancel() {
    if (!jobId) return;
    setCancelling(true);
    try {
      await deleteJob(jobId);
      setPollKey((k) => k + 1);
    } catch (e) {
      setCancelling(false);
      setPollError(asApiError(e));
    }
  }

  async function discard() {
    if (!jobId) return;
    try {
      await deleteJob(jobId);
      reset();
    } catch (e) {
      setConfirmDiscard(false);
      setPollError(asApiError(e));
    }
  }

  const running = job !== null && (job.status === "queued" || job.status === "running") && !pollError;
  const materials = job?.status === "completed" ? job.result?.materials ?? [] : [];
  const current = materials.find((m) => m.format === tab) ?? materials[0];

  function choose(format: Format) {
    setTab(format);
    setUrl(jobId, format);
  }

  return (
    <>
      <header className="masthead">
        <div className="container masthead-row">
          <Link className="brand" href="/" aria-label="Mosaic Learning, home">
            <Logo />
            <span className="wordmark">Mosaic Learning</span>
          </Link>
          <p className="byline">See how it all fits together.</p>
        </div>
        <div className="container"><hr className="rule--double" /></div>
      </header>

      <main className="container layout">
        <section className="desk" aria-labelledby="desk-title">
          <h1 id="desk-title">Turn a lecture into study material</h1>
          <RequestForm
            health={health}
            busy={submitting || running}
            selected={selected}
            onSelect={setSelected}
            onSubmit={start}
            serverError={submitError}
          />
        </section>

        <section className="edition" aria-labelledby="edition-title">
          <h2 id="edition-title">Results</h2>

          {!job && !pollError && (
            <GhostBoard formats={selected} />
          )}

          {running && job && <Progress job={job} cancelling={cancelling} onCancel={cancel} />}

          {pollError && (
            <div className="well notice" role="alert">
              <p>{errorMessage(pollError)}</p>
              <div className="actions">
                {pollError.code !== "not_found" && (
                  <button type="button" className="btn btn--secondary" onClick={() => { setPollError(null); setPollKey((k) => k + 1); }}>
                    Check again
                  </button>
                )}
                <button type="button" className="btn btn--secondary" onClick={reset}>Start over</button>
              </div>
            </div>
          )}

          {!pollError && job?.status === "failed" && (
            <div className="well notice" role="alert">
              <p>{job.error ? errorMessage(job.error) : "This could not be completed."}</p>
              <div className="actions">
                {job.error?.retryable && lastRequest && (
                  <button type="button" className="btn btn--primary" disabled={submitting} onClick={() => void start(lastRequest)}>
                    Try again
                  </button>
                )}
                <button type="button" className="btn btn--secondary" onClick={reset}>Start over</button>
              </div>
            </div>
          )}

          {!pollError && job?.status === "cancelled" && (
            <div className="well notice">
              <p>{errorMessage({ ...unexpected, code: "job_cancelled" })}</p>
              <div className="actions">
                <button type="button" className="btn btn--secondary" onClick={reset}>Start over</button>
              </div>
            </div>
          )}

          {!pollError && current && (
            <>
              <Board materials={materials} selected={current.format} onSelect={choose} />
              <Reader material={current} />
              <div className="actions edition-actions">
                {confirmDiscard ? (
                  <>
                    <span className="meta">Delete these results?</span>
                    <button type="button" className="btn btn--primary" onClick={() => void discard()}>Delete</button>
                    <button type="button" className="btn btn--secondary" onClick={() => setConfirmDiscard(false)}>Keep it</button>
                  </>
                ) : (
                  <>
                    <button type="button" className="btn btn--secondary" onClick={() => setConfirmDiscard(true)}>Delete results</button>
                    <button type="button" className="btn btn--secondary" onClick={reset}>Start over</button>
                  </>
                )}
              </div>
            </>
          )}
        </section>
      </main>

    </>
  );
}
