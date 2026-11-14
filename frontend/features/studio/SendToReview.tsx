"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type JobRequest } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";

/** Put the finished text materials in the review queue. The backend fetches them by job id. */
export function SendToReview({ jobId, request }: { jobId: string; request: JobRequest }) {
  const [state, setState] = useState<"idle" | "sending" | { sent: number } | string>("idle");

  async function send() {
    setState("sending");
    try {
      const { items } = await call(backend.POST("/api/v1/teacher/submissions", {
        params: { header: CSRF },
        body: { job_id: jobId, source: { transcript_text: request.transcript_text, grade: request.grade, subject: request.subject, output_language: request.output_language } },
      }));
      setState({ sent: items.length });
    } catch (e) {
      setState(portalMessage(asApiError(e), {
        conflict: "Nothing was sent. These were already sent, or there is no text material to review (videos are not reviewed yet).",
        upstream_unavailable: "The generation service could not be reached. Try again in a moment.",
      }));
    }
  }

  if (typeof state === "object") {
    return (
      <div className="well kind-present" role="status">
        <p><strong className="num">{state.sent}</strong> {state.sent === 1 ? "material is" : "materials are"} in your review queue.</p>
        <div className="actions"><Link className="btn btn--kind btn--small" href="/teacher/reviews">Open reviews</Link></div>
      </div>
    );
  }
  return (
    <div className="actions kind-present">
      <Button variant="kind" disabled={state === "sending"} onClick={() => void send()}>Send to my review queue</Button>
      <span className="meta">Notes, quiz, slides and explanation. Videos are not reviewed yet.</span>
      {typeof state === "string" && state !== "idle" && state !== "sending" && <p className="field-error" role="alert">{state}</p>}
    </div>
  );
}
