"use client";

import { useEffect, useState } from "react";
import type { Job } from "@/lib/api/engine";
import { formatClock, stepsFor } from "@/lib/copy";

export function Progress({ job, cancelling, onCancel }: { job: Job; cancelling: boolean; onCancel: () => void }) {
  const [started] = useState(() => Date.now());
  const [now, setNow] = useState(started);
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), 1000);
    return () => clearInterval(id);
  }, []);

  const steps = stepsFor(job.formats);
  const current = Math.max(0, steps.findIndex((s) => s.stages.includes(job.stage)));

  return (
    <div className="progress">
      <p role="status" className="visually-hidden">{steps[current].label}</p>
      <ol className="steps">
        {steps.map((s, i) => (
          <li key={s.label} className={i === current ? "is-current" : undefined} aria-current={i === current ? "step" : undefined}>
            <span>{s.label}</span>
            <span className="meta">{i < current ? "Done" : i === current ? "Working" : "Waiting"}</span>
          </li>
        ))}
      </ol>
      <div className="field-row">
        <span className="meta num">Time so far {formatClock((now - started) / 1000)}</span>
        <button type="button" className="btn btn--secondary" disabled={cancelling} onClick={onCancel}>
          {cancelling ? "Cancelling…" : "Cancel"}
        </button>
      </div>
    </div>
  );
}
