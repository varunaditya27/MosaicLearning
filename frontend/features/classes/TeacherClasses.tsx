"use client";

import { Glyph } from "@/components/brand/Glyph";
import Link from "next/link";
import { useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { Notice } from "@/components/ui/Notice";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, slugify, subjectLabel } from "@/lib/copy";
import { JoinCode } from "./JoinCode";
import { EmptyState } from "@/components/ui/EmptyState";

const GRADES = Array.from({ length: 12 }, (_, i) => i + 1);

function NewClass({ onCreated }: { onCreated: () => void }) {
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true);
    setError(null);
    try {
      await call(backend.POST("/api/v1/classes", {
        params: { header: CSRF },
        body: { name: String(data.get("name")).trim(), grade: Number(data.get("grade")), subject: slugify(String(data.get("subject"))) },
      }));
      form.reset();
      onCreated();
    } catch (e) {
      setError(asApiError(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="inline-form well" onSubmit={submit} noValidate>
      <div className="field">
        <label htmlFor="class-name">Class name</label>
        <input id="class-name" name="name" type="text" required maxLength={80} placeholder="Class 7A Science" />
      </div>
      <div className="field">
        <label htmlFor="class-grade">Grade</label>
        <select id="class-grade" name="grade" defaultValue="7">{GRADES.map((g) => <option key={g} value={g}>{g}</option>)}</select>
      </div>
      <div className="field">
        <label htmlFor="class-subject">Subject</label>
        <input id="class-subject" name="subject" type="text" required placeholder="science" />
      </div>
      <Button type="submit" variant="primary" busy={busy}><Glyph name="plus" />{busy ? "Creating…" : "Create class"}</Button>
      {error && <p className="field-error" role="alert">{portalMessage(error)}</p>}
    </form>
  );
}

/** The teacher's numbers at a glance. Each tile keeps the colour of what it counts. */
function Stats({ classes, students, waiting, approved }: { classes: number; students: number; waiting: number; approved: number }) {
  const tiles = [
    { kind: "present", label: classes === 1 ? "Class" : "Classes", value: classes },
    { kind: "watch", label: students === 1 ? "Student" : "Students", value: students },
    { kind: "practice", label: "Waiting for review", value: waiting },
    { kind: "read", label: "Approved", value: approved },
  ];
  return (
    <ul className="stats" aria-label="At a glance">
      {tiles.map((t, i) => (
        <li key={t.label} className={`stat kind-${t.kind}`} style={{ "--i": i } as React.CSSProperties}>
          <span className="stat__value num">{t.value}</span>
          <span className="stat__label">{t.label}</span>
        </li>
      ))}
    </ul>
  );
}

export function TeacherClasses() {
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const pending = useAsync(() => call(backend.GET("/api/v1/teacher/reviews", { params: { query: { status: "pending", limit: 100 } } })));
  const approved = useAsync(() => call(backend.GET("/api/v1/teacher/reviews", { params: { query: { status: "approved", limit: 100 } } })));
  const waiting = pending.data?.items.length ?? 0;
  const classItems = classes.data?.items ?? [];

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Your classes</h1>
          <p>Share a join code with your students. They can study what you approve.</p>
        </div>
        <Link className="btn btn--primary" href="/studio"><Glyph name="plus" />Create material</Link>
      </div>

      {classes.data && pending.data && approved.data && classItems.length > 0 && (
        <Stats classes={classItems.length} students={classItems.reduce((n, c) => n + c.member_count, 0)} waiting={waiting} approved={approved.data.items.length} />
      )}

      {waiting > 0 && (
        <div className="well waiting kind-practice">
          <p><strong>{waiting}</strong> {waiting === 1 ? "material is" : "materials are"} waiting for your review.</p>
          <Link className="btn btn--kind btn--small" href="/teacher/reviews">Review now</Link>
        </div>
      )}

      <NewClass onCreated={classes.reload} />

      {classes.error && <Notice message={portalMessage(classes.error)}><Button onClick={classes.reload}>Try again</Button></Notice>}
      {classes.loading && <div className="lib-grid" aria-busy="true">{[0, 1].map((i) => <div key={i} className="skeleton" />)}</div>}
      {classes.data?.items.length === 0 && (
        <EmptyState art="mosaic" kind="present" title="No classes yet">
          Create your first class above. You get a join code to give your students.
        </EmptyState>
      )}
      {classes.data && classes.data.items.length > 0 && (
        <ul className="lib-grid">
          {classes.data.items.map((c, i) => (
            <li key={c.id} className="lib-card kind-present" style={{ "--i": i } as React.CSSProperties}>
              <div className="lib-facts">
                <span className="chip">Grade {c.grade}</span>
                <span className="chip chip--plain">{subjectLabel(c.subject)}</span>
                <span className="chip chip--plain num">{c.member_count} {c.member_count === 1 ? "student" : "students"}</span>
              </div>
              <h2>{c.name}</h2>
              {c.join_code && <JoinCode code={c.join_code} />}
              <div className="actions"><Link className="btn btn--kind btn--small" href={`/teacher/classes/${c.id}`}>Open class</Link></div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
