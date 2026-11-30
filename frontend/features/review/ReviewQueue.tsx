"use client";

import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Notice } from "@/components/ui/Notice";
import { FORMAT, shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, type Schemas } from "@/lib/api/client";
import { portalMessage } from "@/lib/copy";
import { Glyph, glyphOf } from "@/components/brand/Glyph";
import { EmptyState } from "@/components/ui/EmptyState";

type Status = Schemas["ReviewStatus"];
const TABS: { id: Status | "all"; label: string }[] = [
  { id: "pending", label: "Waiting for you" },
  { id: "approved", label: "Approved" },
  { id: "changes_requested", label: "Changes asked for" },
  { id: "all", label: "All" },
];
const STATUS_LABEL: Record<Status, string> = { draft: "Not sent yet", pending: "Waiting for you", approved: "Approved", changes_requested: "Changes asked for" };

function ReviewList({ status }: { status: Status | "all" }) {
  const reviews = useAsync(() => call(backend.GET("/api/v1/teacher/reviews", { params: { query: { limit: 100, ...(status === "all" ? {} : { status }) } } })));
  if (reviews.error) return <Notice message={portalMessage(reviews.error)}><Button onClick={reviews.reload}>Try again</Button></Notice>;
  if (!reviews.data) return <div className="lib-grid" aria-busy="true"><div className="skeleton" /><div className="skeleton" /></div>;
  if (reviews.data.items.length === 0) {
    return (
      <EmptyState art={status === "pending" ? "done" : "missing"} kind={status === "pending" ? "watch" : "read"} title={status === "pending" ? "Nothing is waiting" : "Nothing here"}>
        {status === "pending" ? "New material from your lectures appears here for your approval." : "Nothing matches this filter."}
      </EmptyState>
    );
  }
  return (
    <ul className="rows panel">
      {reviews.data.items.map((r) => (
        <li key={r.id} className={`row kind-${FORMAT[r.format].kind}`}>
          <span className="chip"><Glyph name={glyphOf(r.format)} /> {FORMAT[r.format].label}</span>
          <span className="row-title">{r.title}</span>
          {!r.ai_review_passed && <span className="chip chip--warn">Read carefully</span>}
          {status === "all" && <span className="meta">{STATUS_LABEL[r.status]}</span>}
          <span className="meta">{shortDate(r.created_at)}</span>
          <Link className="btn btn--secondary btn--small" href={`/teacher/reviews/${r.id}`}>{r.status === "pending" ? "Review" : "Open"}</Link>
        </li>
      ))}
    </ul>
  );
}

export function ReviewQueue() {
  const [tab, setTab] = useState<Status | "all">("pending");
  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Reviews</h1>
          <p>Read each material before your students see it.</p>
        </div>
      </div>
      <div className="tabs-pill" role="group" aria-label="Show">
        {TABS.map((t) => <button key={t.id} type="button" aria-pressed={tab === t.id} onClick={() => setTab(t.id)}>{t.label}</button>)}
      </div>
      <ReviewList key={tab} status={tab} />
    </main>
  );
}
