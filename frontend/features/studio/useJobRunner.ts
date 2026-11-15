"use client";

import { useEffect, useState } from "react";
import {
  ApiError, asApiError, createJob, createLectureJob, deleteJob, getHealth, getJob, saveLectureTranscript,
  type Format, type Health, type Job, type JobRequest, type Problem,
} from "@/lib/api/engine";
import { backend, call, CSRF } from "@/lib/api/client";
import { setUrl, urlParam } from "@/lib/url";

const POLL_MS = 1500;
const MAX_POLL_FAILURES = 3;
const unexpected: Problem = { title: "Unexpected error", status: 0, code: "internal_error", retryable: false };

export const cancelledProblem: Problem = { ...unexpected, code: "job_cancelled" };

/** Delete the copy saved to the teacher's account, unless it was never saved or has already been sent for review. */
async function forgetDrafts(jobId: string) {
  try {
    await call(backend.DELETE("/api/v1/teacher/submissions/{job_id}", { params: { path: { job_id: jobId }, header: CSRF } }));
  } catch (e) {
    const code = asApiError(e).code;
    if (code !== "not_found" && code !== "conflict") throw e;
  }
}

/** Everything about one request at a time: starting it, polling it, cancelling it and reading its results. */
export function useJobRunner() {
  const [health, setHealth] = useState<Health | null>(null);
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
  const [lastLecture, setLastLecture] = useState<string | null>(null);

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

  async function start(request: JobRequest, lectureId: string | null = null) {
    setSubmitting(true);
    setSubmitError(null);
    setLastRequest(request);
    setLastLecture(lectureId);
    try {
      if (lectureId) await saveLectureTranscript(lectureId, request.transcript_text);
      const created = lectureId ? await createLectureJob(lectureId, request) : await createJob(request);
      setJob(created);
      setJobId(created.job_id);
      setTab(null);
      setPollError(null);
      setUrl(created.job_id, null);
      return created;
    } catch (e) {
      setSubmitError(asApiError(e));
      return null;
    } finally {
      setSubmitting(false);
    }
  }

  function resume(id: string) {
    setJob(null);
    setJobId(id);
    setTab(null);
    setPollError(null);
    setUrl(id, null);
    setPollKey((k) => k + 1);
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
      await forgetDrafts(jobId);
      await deleteJob(jobId);
      reset();
    } catch (e) {
      setConfirmDiscard(false);
      setPollError(asApiError(e));
    }
  }

  function choose(format: Format) {
    setTab(format);
    setUrl(jobId, format);
  }

  function checkAgain() {
    setPollError(null);
    setPollKey((k) => k + 1);
  }

  const running = job !== null && (job.status === "queued" || job.status === "running") && !pollError;
  const materials = job?.status === "completed" ? job.result?.materials ?? [] : [];
  const current = materials.find((m) => m.format === tab) ?? materials[0];

  return {
    health, job, running, materials, current, submitting, submitError, pollError, cancelling, confirmDiscard, lastRequest, lastLecture,
    setConfirmDiscard, start, resume, reset, cancel, discard, choose, checkAgain,
  };
}

export type JobRunner = ReturnType<typeof useJobRunner>;
