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

  useEffect(() => {
    return listen(
      `/api/v1/jobs/${jobId}/stream`,
      {
        snapshot: (data) => setStage((data as Schemas["JobSnapshotEvent"]).job.stage),
        stage: (data) => setStage((data as Schemas["JobStageEvent"]).stage),
        completed: (data, close) => { close(); onEnd({ status: "completed", result: (data as Schemas["JobCompletedEvent"]).result }); },
        failed: (data, close) => { close(); onEnd({ status: "failed", error: (data as Schemas["JobFailedEvent"]).error as Problem }); },
        cancelled: (_, close) => { close(); onEnd({ status: "cancelled" }); },
      },
      () => setLost(true),
      (failures) => setLost(failures >= 3),
    );
  }, [jobId, onEnd]);

  async function stop() {
    setStopping(true);
    try {
      await call(backend.POST("/api/v1/jobs/{job_id}/cancel", { params: { path: { job_id: jobId }, header: CSRF } }));
    } catch {
      setStopping(false);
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
      {lost ? <span className="meta">Reconnecting…</span>
        : <Button small onClick={() => void stop()} disabled={stopping}>{stopping ? "Stopping…" : "Stop"}</Button>}
    </div>
  );
}
