"use client";

import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, asApiError, createJob, createLectureJob, deleteJob, getHealth, getJob, type Format, type Health, type Job, type JobRequest, type Problem } from "@/lib/api/engine";
import { saveLectureTranscript } from "@/lib/api/lectures";
import { backend, call, CSRF } from "@/lib/api/client";
import { listen } from "@/lib/api/stream";
import { setUrl } from "@/lib/url";

const MAX_RECONNECT_FAILURES = 3;
const streamStopped: Problem = { title: "Live updates stopped", status: 0, code: "network", retryable: true };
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
  const params = useSearchParams();
  const [jobId, setJobId] = useState<string | null>(() => params.get("job"));
  const [job, setJob] = useState<Job | null>(null);
  const [tab, setTab] = useState<Format | null>(() => params.get("tab") as Format | null);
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

  // The job arrives as a stream, so progress shows the moment it changes. A browser reconnects by itself and the first
  // event after that is the current state; only a long outage or a refusal reaches the person, who can then check again.
  useEffect(() => {
    if (!jobId) return;
    let live = true;
    const stop = listen(
      `/api/v1/jobs/${encodeURIComponent(jobId)}/stream`,
      {
        job: (data, close) => {
          const next = data as Job;
          setJob(next);
          setPollError(null);
          if (next.status === "completed" || next.status === "failed" || next.status === "cancelled") {
            setCancelling(false);
            close();
          }
        },
      },
      () => {
        // Refused for good: ask once why, so a deleted job reads as "not found" and anything else as a stopped stream.
        getJob(jobId).then(
          () => live && setPollError(new ApiError(streamStopped)),
          (e) => live && setPollError(asApiError(e)),
        );
      },
      (failures) => {
        if (failures >= MAX_RECONNECT_FAILURES) {
          stop();
          setPollError(new ApiError(streamStopped));
        }
      },
    );
    return () => {
      live = false;
      stop();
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
