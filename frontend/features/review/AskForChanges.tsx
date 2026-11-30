"use client";

import Link from "next/link";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError, type Problem } from "@/lib/api/engine";
import { listen } from "@/lib/api/stream";
import { errorMessage, portalMessage } from "@/lib/copy";

/**
 * Ask for changes: the teacher writes feedback, the backend regenerates this one material with it, and a new version
 * arrives as a new review. The page can be left while it runs; the new review then appears in the queue.
 */
export function AskForChanges({ reviewId, status, onChanged }: { reviewId: string; status: Schemas["ReviewStatus"]; onChanged: () => void }) {
  const [open, setOpen] = useState(false);
  const [text, setText] = useState("");
  const [jobId, setJobId] = useState<string | null>(null);
  const [nextReview, setNextReview] = useState<string | null | undefined>(undefined); // undefined: not finished yet
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // One key per attempt, kept while the same request is retried, so a double click starts one job.
  const key = useRef<string | null>(null);

  // The backend streams this job's progress; its last event says how it ended.
  useEffect(() => {
    if (!jobId) return;
    let live = true;
    const stop = listen(
      `/api/v1/jobs/${jobId}/stream`,
      {
        completed: (data, close) => {
          close();
          const { result } = data as Schemas["JobCompletedEvent"];
          const content = result.kind === "content" ? result.items[0].content_id : null;
          void call(backend.GET("/api/v1/teacher/reviews", { params: { query: { status: "pending", limit: 100 } } })).then(
            ({ items }) => items.find((r) => r.content_id === content)?.id ?? null,
            () => null,
          ).then((next) => {
            if (!live) return;
            setJobId(null);
            setNextReview(next);
            onChanged();
          });
        },
        failed: (data, close) => {
          close();
          setJobId(null);
          setError(errorMessage((data as Schemas["JobFailedEvent"]).error as Problem));
          key.current = null;
          onChanged();
        },
      },
      () => {
        // An ended session also closes the stream; this call then sends the person to sign in instead (renew.ts).
        void call(backend.GET("/api/v1/jobs/{job_id}/status", { params: { path: { job_id: jobId } } })).finally(() => {
          if (!live) return;
          setJobId(null);
          setError("We lost track of this request. Reload the page to see the new version.");
          onChanged();
        });
      },
    );
    return () => { live = false; stop(); };
  }, [jobId, onChanged]);

  async function ask(event: FormEvent) {
    event.preventDefault();
    key.current ??= crypto.randomUUID();
    setBusy(true);
    setError(null);
    try {
      const job = await call(backend.POST("/api/v1/teacher/reviews/{review_id}/reject", {
        params: { path: { review_id: reviewId }, header: { ...CSRF, "Idempotency-Key": key.current } },
        body: { feedback: text.trim() },
      }));
      setJobId(job.id);
      setOpen(false);
      setText("");
      onChanged();
    } catch (e) {
      setError(portalMessage(asApiError(e), { conflict: "This was already decided. Reload to see the latest." }));
    } finally {
      setBusy(false);
    }
  }

  if (jobId) {
    return (
      <div className="well kind-watch" role="status">
        <p><span className="chip chip--live">Working</span> Making a new version from your feedback. This can take a minute.</p>
      </div>
    );
  }
  if (nextReview !== undefined) {
    return (
      <div className="well kind-present" role="status">
        <p>A new version is ready for your review.</p>
        <div className="actions">
          <Link className="btn btn--kind btn--small" href={nextReview ? `/teacher/reviews/${nextReview}` : "/teacher/reviews"}>Open the new version</Link>
        </div>
      </div>
    );
  }
  if (status === "changes_requested") {
    return (
      <div className="well" role="status">
        <p>You asked for changes. The new version appears in your queue when it is ready.</p>
        <div className="actions">
          <Button small onClick={onChanged}>Check again</Button>
          <Link className="btn btn--secondary btn--small" href="/teacher/reviews">Back to reviews</Link>
        </div>
      </div>
    );
  }
  if (status !== "pending") return null;

  return (
    <div className="ask kind-present">
      {!open && <Button onClick={() => setOpen(true)}>Ask for changes</Button>}
      {open && (
        <form className="form" onSubmit={ask}>
          <div className="field">
            <label htmlFor="feedback">What should change?</label>
            <textarea id="feedback" rows={4} required maxLength={2000} value={text} onChange={(e) => { setText(e.target.value); key.current = null; }}
              placeholder="For example: add a section on why plants need water, and make the quiz easier." />
            <span className="meta num">{text.length} / 2000</span>
          </div>
          <div className="actions">
            <Button type="submit" variant="kind" busy={busy} disabled={text.trim().length === 0}>{busy ? "Sending…" : "Send feedback"}</Button>
            <Button disabled={busy} onClick={() => setOpen(false)}>Cancel</Button>
          </div>
        </form>
      )}
      {error && <p className="field-error" role="alert">{error}</p>}
    </div>
  );
}
