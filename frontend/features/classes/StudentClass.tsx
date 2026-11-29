"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { useSession } from "@/features/auth/session";
import { FORMAT, shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, subjectLabel } from "@/lib/copy";
import { Glyph, glyphOf } from "@/components/brand/Glyph";
import { EmptyState } from "@/components/ui/EmptyState";
import { Loading } from "@/components/ui/Loading";

export function StudentClass({ classId }: { classId: string }) {
  const { user } = useSession();
  const router = useRouter();
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const materials = useAsync(() => call(backend.GET("/api/v1/classes/{class_id}/materials", { params: { path: { class_id: classId }, query: { limit: 100 } } })));
  const [leaving, setLeaving] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<ApiError | null>(null);
  const cls = classes.data?.items.find((c) => c.id === classId);
  useDocumentTitle(cls?.name);

  async function leave() {
    setError(null);
    setBusy(true);
    try {
      await call(backend.DELETE("/api/v1/classes/{class_id}/members/{user_id}", { params: { path: { class_id: classId, user_id: user!.id }, header: CSRF } }));
      router.replace("/student");
    } catch (e) {
      setError(asApiError(e));
      setBusy(false);
    }
  }

  const failed = classes.error ?? materials.error;
  if (failed?.code === "not_found" || (classes.data && !cls)) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" mood="unsure" kind="read" role="alert" title="You are not in this class"
          actions={<Link className="btn btn--secondary" href="/student">Back to my classes</Link>}>
          You may have left it, or your teacher removed you. Ask them for the join code to come back.
        </EmptyState>
      </main>
    );
  }
  if (failed) {
    return (
      <main id="main" className="container page">
        <EmptyState art="broken" mood="oops" kind="read" role="alert" title="We could not load this class"
          actions={<><Button onClick={() => { classes.reload(); materials.reload(); }}>Try again</Button><Link className="btn btn--secondary" href="/student">Back to my classes</Link></>}>
          {portalMessage(failed)}
        </EmptyState>
      </main>
    );
  }
  if (!cls) return <main id="main" className="container page"><Loading /></main>;

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href="/student">My classes</Link> / {cls.name}</p>
          <h1>{cls.name}</h1>
          <div className="lib-facts"><span className="chip kind-practice">Grade {cls.grade}</span><span className="chip chip--plain">{subjectLabel(cls.subject)}</span></div>
        </div>
        {leaving ? (
          <span className="actions">
            <span className="meta">Leave this class?</span>
            <Button small variant="primary" busy={busy} onClick={() => void leave()}>{busy ? "Leaving…" : "Leave"}</Button>
            <Button small disabled={busy} onClick={() => setLeaving(false)}>Stay</Button>
          </span>
        ) : <Button small onClick={() => setLeaving(true)}>Leave class</Button>}
      </div>
      {error && <p className="field-error" role="alert">{portalMessage(error)}</p>}

      {materials.loading && <Loading />}
      {materials.data?.items.length === 0 && (
        <EmptyState art="missing" mood="curious" kind="read" title="Nothing shared yet">
          When your teacher shares notes, quizzes or slides, they appear here.
        </EmptyState>
      )}
      {materials.data && materials.data.items.length > 0 && (
        <ul className="lib-grid">
          {materials.data.items.map((m, i) => (
            <li key={m.content_id} className={`lib-card lib-card--tile kind-${FORMAT[m.format].kind}`} style={{ "--i": i } as React.CSSProperties}>
              <p className="lib-tile__label"><Glyph name={glyphOf(m.format)} /> {FORMAT[m.format].label}</p>
              <h2>{m.title}</h2>
              <div className="lib-tile__foot">
                <Link className="btn btn--paper btn--small" href={`/student/materials/${m.content_id}`}>{m.format === "quiz" ? "Take the quiz" : "Read"}</Link>
                <span className="meta">{shortDate(m.published_at)}</span>
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
