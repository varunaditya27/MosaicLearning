"use client";

import Link from "next/link";
import { useEffect, useState, type FormEvent } from "react";
import { Companion } from "@/components/companion/Companion";
import type { Mood } from "@/components/companion/types";
import { Button } from "@/components/ui/Button";
import { Loading } from "@/components/ui/Loading";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF } from "@/lib/api/client";
import { asApiError, type ApiError } from "@/lib/api/engine";
import { portalMessage, subjectLabel } from "@/lib/copy";
import { EmptyState } from "@/components/ui/EmptyState";

const KINDS = ["practice", "present", "watch", "read"] as const;

export function StudentClasses() {
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const [error, setError] = useState<ApiError | null>(null);
  const [busy, setBusy] = useState(false);
  const [mood, setMood] = useState<Mood>("hello");

  // A reaction to joining, or failing to, lasts a few seconds and then she settles.
  useEffect(() => {
    if (mood === "hello" || mood === "idle") return;
    const timer = setTimeout(() => setMood("idle"), 3500);
    return () => clearTimeout(timer);
  }, [mood]);

  async function join(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    setBusy(true);
    setError(null);
    try {
      await call(backend.POST("/api/v1/classes/join", { params: { header: CSRF }, body: { code: String(new FormData(form).get("code")).trim().toUpperCase() } }));
      form.reset();
      classes.reload();
      setMood("celebrating");
    } catch (e) {
      setError(asApiError(e));
      setMood("unsure");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>My classes</h1>
          <p>Study what your teachers share with you.</p>
        </div>
        {classes.data?.items.length !== 0 && <Companion mood={mood} className="page-head__companion" />}
      </div>

      <form className="inline-form well" onSubmit={join} noValidate>
        <div className="field">
          <label htmlFor="code">Join a class with a code</label>
          <input id="code" name="code" type="text" required maxLength={6} autoComplete="off" spellCheck={false} className="code-input" placeholder="ABC234" />
        </div>
        <Button type="submit" variant="primary" busy={busy}>{busy ? "Joining…" : "Join"}</Button>
        {error && <p className="field-error" role="alert">{portalMessage(error, { not_found: "That code does not match a class. Check it with your teacher.", validation_failed: "A code is 6 letters and numbers." })}</p>}
      </form>

      {classes.error && (
        <EmptyState art="broken" mood="oops" kind="practice" role="alert" title="We could not load your classes" actions={<Button onClick={classes.reload}>Try again</Button>}>
          {portalMessage(classes.error)}
        </EmptyState>
      )}
      {classes.loading && <Loading count={2} />}
      {classes.data?.items.length === 0 && (
        <EmptyState art="missing" mood="curious" kind="practice" title="You have not joined a class">
          Ask your teacher for the 6-character code and enter it above.
        </EmptyState>
      )}
      {classes.data && classes.data.items.length > 0 && (
        <ul className="lib-grid">
          {classes.data.items.map((c, i) => (
            <li key={c.id} className={`lib-card lib-card--tile kind-${KINDS[i % KINDS.length]}`} style={{ "--i": i } as React.CSSProperties}>
              <p className="lib-tile__label">Grade {c.grade} {subjectLabel(c.subject)}</p>
              <h2>{c.name}</h2>
              <div className="lib-tile__foot">
                <Link className="btn btn--paper btn--small" href={`/student/classes/${c.id}`}>Open class</Link>
              </div>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
