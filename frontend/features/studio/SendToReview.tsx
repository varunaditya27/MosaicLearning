"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";

const AUTO_RETRIES = 3;
const MESSAGES = { upstream_unavailable: "The service that makes your material is not reachable. Try again in a minute." };

/**
 * A finished job is saved to the teacher's account as soon as it appears, so a restart of the generation service cannot
 * lose it. The button then puts the saved drafts in the review queue. Saving again is safe: the backend returns what it has.
 */
export function SendToReview({ jobId }: { jobId: string }) {
  const saved = useAsync(() => call(backend.POST("/api/v1/teacher/submissions", { params: { header: CSRF }, body: { job_id: jobId } })));
  const [sent, setSent] = useState<Schemas["Review"][] | null>(null);
  const [sending, setSending] = useState(false);
  const [problem, setProblem] = useState<string | null>(null);
  const [retries, setRetries] = useState(0);

  // A failed save that is worth repeating (the connection dropped, the service restarted) is tried again by itself,
  // a little later each time, and at once when the browser says it is back online. Saving again is safe.
  const failed = saved.error;
  const { reload } = saved;
  useEffect(() => {
    if (!failed?.problem.retryable || retries >= AUTO_RETRIES) return;
    const timer = setTimeout(() => { setRetries((n) => n + 1); reload(); }, 2000 * (retries + 1));
    return () => clearTimeout(timer);
  }, [failed, retries, reload]);
  useEffect(() => {
    if (!failed) return;
    const back = () => reload();
    window.addEventListener("online", back);
    return () => window.removeEventListener("online", back);
  }, [failed, reload]);

  async function send() {
    setSending(true);
    setProblem(null);
    try {
      const { items } = await call(backend.POST("/api/v1/teacher/submissions/{job_id}/send", { params: { path: { job_id: jobId }, header: CSRF } }));
      setSent(items);
    } catch (e) {
      setProblem(portalMessage(asApiError(e), MESSAGES));
    } finally {
      setSending(false);
    }
  }

  // A video-only job has no text material to save. Nothing to offer.
  if (saved.error?.code === "conflict") return null;
  if (saved.error) {
    return (
      <div className="actions kind-present">
        <p className="field-error" role="alert">{portalMessage(saved.error, MESSAGES)}</p>
        <Button variant="secondary" onClick={saved.reload}>Try again</Button>
      </div>
    );
  }
  if (!saved.data) return <p className="meta kind-present" role="status">Saving your material to your account.</p>;

  const items = sent ?? saved.data.items;
  const waiting = items.filter((r) => r.status === "pending").length;
  if (items.every((r) => r.status !== "draft")) {
    return (
      <div className="well kind-present" role="status">
        <p><strong className="num">{waiting}</strong> {waiting === 1 ? "material is" : "materials are"} in your review queue.</p>
        <div className="actions"><Link className="btn btn--kind btn--small" href="/teacher/reviews">Open reviews</Link></div>
      </div>
    );
  }
  return (
    <div className="actions kind-present">
      <Button variant="kind" busy={sending} onClick={() => void send()}>{sending ? "Sending…" : "Send to my review queue"}</Button>
      <span className="meta">Saved to your account. Notes, quiz, slides and explanation. Videos are not reviewed yet.</span>
      {problem && <p className="field-error" role="alert">{problem}</p>}
    </div>
  );
}
