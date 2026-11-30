"use client";

import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import type { Problem } from "@/lib/api/engine";
import { listen } from "@/lib/api/stream";

type Stage = NonNullable<Schemas["Job"]["stage"]>;
export type Outcome =
  | { status: "completed"; result: Schemas["JobResult"] }
  | { status: "failed"; error: Problem }
  | { status: "cancelled" };

/**
 * Follows one backend job on its event stream: the step it is on, a Stop button, and how it ended. The stream starts with
 * a snapshot, so reopening the page picks the job up where it is.
 */
export function JobProgress({ jobId, steps, onEnd }: { jobId: string; steps: { stage: Stage; label: string }[]; onEnd: (o: Outcome) => void }) {
  const [stage, setStage] = useState<Stage | null>(null);
  const [stopping, setStopping] = useState(false);
  const [lost, setLost] = useState(false);
  const [closed, setClosed] = useState(false);
  const [stopFailed, setStopFailed] = useState(false);
  const [tries, setTries] = useState(0);

  useEffect(() => {
    return listen(
      `/api/v1/jobs/${jobId}/stream`,
      {
        // A reconnect always starts with a snapshot, so it also means the connection is back.
        snapshot: (data) => { setLost(false); setStage((data as Schemas["JobSnapshotEvent"]).job.stage); },
        stage: (data) => setStage((data as Schemas["JobStageEvent"]).stage),
        completed: (data, close) => { close(); onEnd({ status: "completed", result: (data as Schemas["JobCompletedEvent"]).result }); },
        failed: (data, close) => { close(); onEnd({ status: "failed", error: (data as Schemas["JobFailedEvent"]).error as Problem }); },
        cancelled: (_, close) => { close(); onEnd({ status: "cancelled" }); },
      },
      // The browser gives up on a stream after a 401 too. Asking for the job's status tells the two apart: an ended
      // session sends the person to sign in (renew.ts), anything else leaves the "lost touch" message.
      () => { void call(backend.GET("/api/v1/jobs/{job_id}/status", { params: { path: { job_id: jobId } } })).finally(() => setClosed(true)); },
      (failures) => setLost(failures >= 3),
    );
  }, [jobId, onEnd, tries]);

  async function stop() {
    setStopping(true);
    setStopFailed(false);
    try {
      await call(backend.POST("/api/v1/jobs/{job_id}/cancel", { params: { path: { job_id: jobId }, header: CSRF } }));
    } catch {
      setStopping(false);
      setStopFailed(true);
    }
  }

  const at = Math.max(0, steps.findIndex((s) => s.stage === stage));
  return (
    <div className="job" role="status" aria-live="polite">
      <ol className="job__steps">
        {steps.map((s, i) => (
          <li key={s.stage} data-state={i < at ? "done" : i === at ? "now" : "next"}>{s.label}</li>
        ))}
      </ol>
      {closed ? (
        <span className="actions">
          <span className="meta">Lost touch with this. It may still be running.</span>
          <Button small onClick={() => { setClosed(false); setLost(false); setTries((n) => n + 1); }}>Check again</Button>
        </span>
      ) : lost ? <span className="meta">Reconnecting…</span>
        : <Button small onClick={() => void stop()} busy={stopping}>{stopping ? "Stopping…" : "Stop"}</Button>}
      {stopFailed && <span className="field-error" role="alert">It could not be stopped. Try again.</span>}
    </div>
  );
}
