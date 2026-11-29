"use client";

import { Glyph, glyphOf, type GlyphName } from "@/components/brand/Glyph";
import Link from "next/link";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { Failed } from "@/components/ui/Failed";
import { Notice } from "@/components/ui/Notice";
import { FORMAT, shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, subjectLabel } from "@/lib/copy";
import { ClassChats } from "@/features/chat/ClassChats";
import { JoinCode } from "./JoinCode";

/** A button that asks "sure?" in place before doing something that cannot be undone. */
function Confirm({ label, question, icon, onConfirm }: { label: string; question: string; icon?: GlyphName; onConfirm: () => Promise<void> }) {
  const [asking, setAsking] = useState(false);
  const [busy, setBusy] = useState(false);
  if (!asking) return <Button small onClick={() => setAsking(true)}>{icon && <Glyph name={icon} />}{label}</Button>;
  return (
    <span className="actions">
      <span className="meta">{question}</span>
      <Button small variant="primary" busy={busy} onClick={() => { setBusy(true); void onConfirm().finally(() => { setBusy(false); setAsking(false); }); }}>Yes</Button>
      <Button small disabled={busy} onClick={() => setAsking(false)}>No</Button>
    </span>
  );
}

export function TeacherClass({ classId }: { classId: string }) {
  // shortcut: there is no "get one class" endpoint, so the class is found in the first 100; upgrade if a teacher can own more.
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const members = useAsync(() => call(backend.GET("/api/v1/classes/{class_id}/members", { params: { path: { class_id: classId }, query: { limit: 100 } } })));
  const materials = useAsync(() => call(backend.GET("/api/v1/classes/{class_id}/materials", { params: { path: { class_id: classId }, query: { limit: 100 } } })));
  const [error, setError] = useState<ApiError | null>(null);

  const cls = classes.data?.items.find((c) => c.id === classId);
  useDocumentTitle(cls?.name);
  const act = (run: () => Promise<unknown>, then: () => void) => async () => {
    setError(null);
    try { await run(); then(); } catch (e) { setError(asApiError(e)); }
  };
  const reloadAll = () => { classes.reload(); members.reload(); materials.reload(); };

  if (classes.error) return <main id="main" className="container page"><Failed error={classes.error} retry={classes.reload} /></main>;
  if (classes.data && !cls) return <main id="main" className="container page"><Notice message="That class could not be found." alert={false}><Link className="btn btn--secondary" href="/teacher">Back to classes</Link></Notice></main>;
  if (!cls) return <main id="main" className="container page" aria-busy="true"><div className="skeleton" /></main>;

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href="/teacher">Classes</Link> / {cls.name}</p>
          <h1>{cls.name}</h1>
          <div className="lib-facts"><span className="chip kind-present">Grade {cls.grade}</span><span className="chip chip--plain">{subjectLabel(cls.subject)}</span></div>
        </div>
        {cls.join_code && (
          <div className="stack">
            <JoinCode code={cls.join_code} />
            <Confirm label="Make a new code" question="The old code will stop working. Make a new one?"
              onConfirm={act(() => call(backend.POST("/api/v1/classes/{class_id}/rotate-code", { params: { path: { class_id: classId }, header: CSRF } })), classes.reload)} />
          </div>
        )}
      </div>
      {error && <p className="field-error" role="alert">{portalMessage(error)}</p>}

      <section aria-labelledby="mat-title" className="panel">
        <h2 id="mat-title">Shared with this class</h2>
        {materials.error && <Failed error={materials.error} retry={materials.reload} />}
        {materials.loading && <div className="skeleton" aria-busy="true" />}
        {materials.data?.items.length === 0 && <p className="meta">Nothing is shared yet. Approve a material in <Link href="/teacher/reviews">Reviews</Link> to share it.</p>}
        <ul className="rows">
          {materials.data?.items.map((m) => (
            <li key={m.content_id} className={`row kind-${FORMAT[m.format].kind}`}>
              <span className="chip"><Glyph name={glyphOf(m.format)} /> {FORMAT[m.format].label}</span>
              <span className="row-title">{m.title}</span>
              <span className="meta">{shortDate(m.published_at)}</span>
              <Confirm label="Stop sharing" icon="cross" question="Students will no longer see it. Stop sharing?"
                onConfirm={act(() => call(backend.POST("/api/v1/teacher/materials/{content_id}/unpublish", { params: { path: { content_id: m.content_id }, header: CSRF }, body: { class_ids: [classId] } })), reloadAll)} />
            </li>
          ))}
        </ul>
      </section>

      <ClassChats classId={classId} />

      <section aria-labelledby="mem-title" className="panel">
        <h2 id="mem-title">Students <span className="meta num">({cls.member_count})</span></h2>
        {members.error && <Failed error={members.error} retry={members.reload} />}
        {members.loading && <div className="skeleton" aria-busy="true" />}
        {members.data?.items.length === 0 && <p className="meta">No one has joined yet. Give students the join code above.</p>}
        <ul className="rows">
          {members.data?.items.map((m) => (
            <li key={m.user_id} className="row">
              <span className="row-title">{m.display_name}</span>
              <span className="meta">Joined {shortDate(m.joined_at)}</span>
              <Confirm label="Remove" icon="cross" question={`Remove ${m.display_name}?`}
                onConfirm={act(() => call(backend.DELETE("/api/v1/classes/{class_id}/members/{user_id}", { params: { path: { class_id: classId, user_id: m.user_id }, header: CSRF } })), reloadAll)} />
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
