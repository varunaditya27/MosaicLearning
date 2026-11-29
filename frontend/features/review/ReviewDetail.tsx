"use client";

import { Glyph, glyphOf } from "@/components/brand/Glyph";
import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Failed } from "@/components/ui/Failed";
import { Notice } from "@/components/ui/Notice";
import { FORMAT, shortDate } from "@/features/materials/format";
import { toMaterial } from "@/features/materials/adapt";
import { Reader } from "@/features/studio/Reader";
import { AskForChanges } from "./AskForChanges";
import { QuizAnswers } from "./QuizAnswers";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, subjectLabel } from "@/lib/copy";

export function ReviewDetail({ reviewId }: { reviewId: string }) {
  const detail = useAsync(() => call(backend.GET("/api/v1/teacher/reviews/{review_id}", { params: { path: { review_id: reviewId } } })));
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  useDocumentTitle(detail.data?.review.title);
  const [chosen, setChosen] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try { await action(); detail.reload(); setChosen([]); } catch (e) { setError(asApiError(e)); } finally { setBusy(false); }
  }

  if (detail.error && !detail.data) return <main id="main" className="container page"><Failed error={detail.error} retry={detail.reload} messages={{ not_found: "This review no longer exists." }}><Link className="btn btn--secondary btn--small" href="/teacher/reviews">Back to reviews</Link></Failed></main>;
  if (!detail.data) return <main id="main" className="container page" aria-busy="true"><div className="skeleton" /></main>;

  const { review, version, published_class_ids: published } = detail.data;
  const material = toMaterial(version.material);
  const allClasses = classes.data?.items ?? [];
  const names = (ids: string[]) => ids.map((id) => allClasses.find((c) => c.id === id)?.name ?? "A class").join(", ");

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href="/teacher/reviews">Reviews</Link> / {review.title}</p>
          <h1>{review.title}</h1>
          <div className="lib-facts">
            <span className={`chip kind-${FORMAT[review.format].kind}`}><Glyph name={glyphOf(review.format)} /> {FORMAT[review.format].label}</span>
            <span className="chip chip--plain">Version {version.version_number}</span>
            <span className="chip chip--plain">{shortDate(review.created_at)}</span>
          </div>
        </div>
      </div>

      {detail.error && <Failed error={detail.error} retry={detail.reload} />}
      <section className="panel decision" aria-labelledby="decide-title">
        <h2 id="decide-title">{review.status === "pending" ? "Share with your classes" : review.status === "approved" ? "Approved" : review.status === "draft" ? "Not sent for review yet" : "Changes asked for"}</h2>
        {!review.ai_review_passed && review.status === "pending" && (
          <p className="meta">This did not pass our quick check, so it may contain mistakes. You can still share it, but read it carefully first.</p>
        )}
        {review.status === "pending" && (
          <>
            {classes.error && <Failed error={classes.error} retry={classes.reload} />}
            {allClasses.length === 0 && classes.data && <p className="meta">You have no classes yet. <Link href="/teacher">Create one</Link> to share this.</p>}
            <div className="choices">
              {allClasses.map((c) => (
                <label key={c.id} className="choice choice--plain kind-present">
                  <input type="checkbox" checked={chosen.includes(c.id)}
                    onChange={(e) => setChosen(e.target.checked ? [...chosen, c.id] : chosen.filter((id) => id !== c.id))} />
                  <span className="choice-text"><span className="choice-name">{c.name}</span><span className="meta">Grade {c.grade}, {subjectLabel(c.subject)}</span></span>
                </label>
              ))}
            </div>
            <div className="actions kind-present">
              <Button variant="kind" busy={busy} disabled={chosen.length === 0}
                onClick={() => void run(() => call(backend.POST("/api/v1/teacher/reviews/{review_id}/approve", { params: { path: { review_id: reviewId }, header: CSRF }, body: { class_ids: chosen } })))}>
                <Glyph name="check" />Approve and share
              </Button>
            </div>
          </>
        )}
        {review.status !== "approved" && <AskForChanges reviewId={reviewId} status={review.status} onChanged={detail.reload} />}
        {review.status === "approved" && (
          <>
            <p>{published.length > 0 ? `Shared with ${names(published)}.` : "Approved, and not shared with any class right now."}</p>
            {published.length > 0 && (
              <div className="actions">
                <Button busy={busy}
                  onClick={() => void run(() => call(backend.POST("/api/v1/teacher/materials/{content_id}/unpublish", { params: { path: { content_id: review.content_id }, header: CSRF }, body: { class_ids: published } })))}>
                  <Glyph name="cross" />Stop sharing
                </Button>
              </div>
            )}
          </>
        )}
        {review.feedback && <p className="meta">Your feedback: {review.feedback}</p>}
        {version.revision_feedback && <p className="meta">This version was made from your feedback: “{version.revision_feedback}”</p>}
        {error && <p className="field-error" role="alert">{portalMessage(error, { conflict: "This was already decided. Reload to see the latest." })}</p>}
      </section>

      {material?.format === "quiz" && review.status === "approved" && (
        <QuizAnswers contentId={review.content_id} versionId={version.id} questions={material.body.questions} />
      )}
      {material ? <Reader material={material} mode="review" /> : <Notice message="This kind of material cannot be shown yet." alert={false} />}
    </main>
  );
}
