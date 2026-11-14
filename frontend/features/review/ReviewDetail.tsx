"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Notice } from "@/components/ui/Notice";
import { FORMAT, shortDate } from "@/features/materials/format";
import { toMaterial } from "@/features/materials/adapt";
import { Reader } from "@/features/studio/Reader";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";

export function ReviewDetail({ reviewId }: { reviewId: string }) {
  const detail = useAsync(() => call(backend.GET("/api/v1/teacher/reviews/{review_id}", { params: { path: { review_id: reviewId } } })));
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const [chosen, setChosen] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);

  async function run(action: () => Promise<unknown>) {
    setBusy(true);
    setError(null);
    try { await action(); detail.reload(); setChosen([]); } catch (e) { setError(asApiError(e)); } finally { setBusy(false); }
  }

  if (detail.error) return <main className="container page"><Notice message={portalMessage(detail.error)}><Link className="btn btn--secondary" href="/teacher/reviews">Back to reviews</Link></Notice></main>;
  if (!detail.data) return <main className="container page" aria-busy="true"><div className="skeleton" /></main>;

  const { review, version, published_class_ids: published } = detail.data;
  const material = toMaterial(version.material, review.title);
  const allClasses = classes.data?.items ?? [];
  const names = (ids: string[]) => ids.map((id) => allClasses.find((c) => c.id === id)?.name ?? "A class").join(", ");

  return (
    <main className="container page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href="/teacher/reviews">Reviews</Link> / {review.title}</p>
          <h1>{review.title}</h1>
          <div className="lib-facts">
            <span className={`chip kind-${FORMAT[review.format].kind}`}>{FORMAT[review.format].label}</span>
            <span className="chip chip--plain">Version {version.version_number}</span>
            <span className="chip chip--plain">{shortDate(review.created_at)}</span>
          </div>
        </div>
      </div>

      <section className="panel decision" aria-labelledby="decide-title">
        <h2 id="decide-title">{review.status === "pending" ? "Share with your classes" : review.status === "approved" ? "Approved" : "Changes asked"}</h2>
        {!review.ai_review_passed && review.status === "pending" && (
          <p className="meta">This did not pass the automatic check. You can still approve it, but read it carefully first.</p>
        )}
        {review.status === "pending" && (
          <>
            {allClasses.length === 0 && classes.data && <p className="meta">You have no classes yet. <Link href="/teacher">Create one</Link> to share this.</p>}
            <div className="choices">
              {allClasses.map((c) => (
                <label key={c.id} className="choice kind-present">
                  <input type="checkbox" checked={chosen.includes(c.id)}
                    onChange={(e) => setChosen(e.target.checked ? [...chosen, c.id] : chosen.filter((id) => id !== c.id))} />
                  <span className="swatch" aria-hidden="true" />
                  <span className="choice-text"><span className="choice-name">{c.name}</span><span className="meta">Grade {c.grade} · {c.subject}</span></span>
                </label>
              ))}
            </div>
            <div className="actions">
              <Button variant="kind" disabled={busy || chosen.length === 0}
                onClick={() => void run(() => call(backend.POST("/api/v1/teacher/reviews/{review_id}/approve", { params: { path: { review_id: reviewId }, header: CSRF }, body: { class_ids: chosen } })))}>
                Approve and share
              </Button>
              <Button disabled title="Available when generation is connected to the backend">Ask for changes</Button>
            </div>
            <p className="meta">Asking for changes needs the generation service connected to the backend, which is not done yet.</p>
          </>
        )}
        {review.status === "approved" && (
          <>
            <p>{published.length > 0 ? `Shared with ${names(published)}.` : "Approved, and not shared with any class right now."}</p>
            {published.length > 0 && (
              <div className="actions">
                <Button disabled={busy}
                  onClick={() => void run(() => call(backend.POST("/api/v1/teacher/materials/{content_id}/unpublish", { params: { path: { content_id: review.content_id }, header: CSRF }, body: { class_ids: published } })))}>
                  Stop sharing
                </Button>
              </div>
            )}
          </>
        )}
        {review.feedback && <p className="meta">Your feedback: {review.feedback}</p>}
        {error && <p className="field-error" role="alert">{portalMessage(error, { conflict: "This was already decided. Reload to see the latest." })}</p>}
      </section>

      {material ? <Reader material={material} mode="review" /> : <Notice message="This kind of material cannot be shown here." alert={false} />}
    </main>
  );
}
