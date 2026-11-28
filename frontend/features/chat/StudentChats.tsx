"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { Companion } from "@/components/companion/Companion";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Loading } from "@/components/ui/Loading";
import { shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { LANGUAGES, portalMessage } from "@/lib/copy";
import { conceptName } from "./Answer";

const PRIVATE = "private";

/** Context from GET /context, or a starting guess when the student has not set one. */
export function useLearningContext() {
  return useAsync(() => call(backend.GET("/api/v1/context", {})).catch(() => ({ grade: 7, subject: "science", language: "en" as const })));
}

/** The student's chats with Mira, newest first, and a box to ask a new question. */
export function StudentChats() {
  const router = useRouter();
  const params = useSearchParams();
  const concept = params.get("concept");
  const chats = useAsync(() => call(backend.GET("/api/v1/conversations", { params: { query: { limit: 100 } } })));
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const context = useLearningContext();
  const [where, setWhere] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const key = useRef<string | null>(null);

  const firstClass = classes.data?.items[0]?.id;
  const place = where ?? firstClass ?? PRIVATE;
  const cls = classes.data?.items.find((c) => c.id === place);

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const text = String(form.get("text")).trim();
    if (!text || !context.data) return;
    setBusy(true);
    setError(null);
    key.current ??= crypto.randomUUID();
    try {
      const conv = await call(backend.POST("/api/v1/conversations", {
        params: { header: CSRF },
        body: {
          grade: cls?.grade ?? Number(form.get("grade") ?? context.data.grade), subject: cls?.subject ?? "science",
          ...(cls ? { class_id: cls.id } : { visibility: "private" as const }), ...(concept ? { concept_id: concept } : {}),
        },
      }));
      const job = await call(backend.POST("/api/v1/conversations/{conversation_id}/messages", {
        params: { path: { conversation_id: conv.id }, header: { ...CSRF, "Idempotency-Key": key.current } },
        body: { text, output_language: String(form.get("language")) as Schemas["Language"], allow_ungrounded: false },
      }));
      router.push(`/student/ask/${conv.id}?job=${job.id}`);
    } catch (e) {
      setError(portalMessage(asApiError(e)));
      key.current = null;
      setBusy(false);
    }
  }

  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Ask Mira</h1>
          <p>Answers come from your textbook, with the pages to read.</p>
        </div>
        <Companion mood={busy ? "thinking" : "curious"} className="page-head__companion" />
      </div>

      {context.data && classes.data && (
        <form className="panel ask-form kind-present" onSubmit={(e) => void ask(e)}>
          {concept && <p className="meta">About {conceptName(concept)}</p>}
          <label className="visually-hidden" htmlFor="ask-text">Your question</label>
          <textarea id="ask-text" name="text" rows={3} required maxLength={2000} placeholder="Why do leaves look green?" autoFocus
            onChange={() => { key.current = null; }} />
          <div className="ask-form__row">
            <div className="field">
              <label htmlFor="ask-where">Who sees it</label>
              <select id="ask-where" value={place} onChange={(e) => setWhere(e.target.value)}>
                {classes.data.items.map((c) => <option key={c.id} value={c.id}>{c.name} (your teacher)</option>)}
                <option value={PRIVATE}>Only me</option>
              </select>
            </div>
            {!cls && (
              <div className="field">
                <label htmlFor="ask-grade">Class</label>
                <select id="ask-grade" name="grade" defaultValue={context.data.grade}>
                  {[6, 7, 8, 9, 10].map((g) => <option key={g} value={g}>Class {g}</option>)}
                </select>
              </div>
            )}
            <div className="field">
              <label htmlFor="ask-lang">Answer in</label>
              <select id="ask-lang" name="language" defaultValue={context.data.language}>
                {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
            </div>
            <Button type="submit" variant="kind" disabled={busy}>{busy ? "Asking…" : "Ask"}</Button>
          </div>
          {cls && <p className="meta">{cls.name}&apos;s teacher can read this chat, with your name. You can make it private later.</p>}
          {error && <p className="field-error" role="alert">{error}</p>}
        </form>
      )}

      {chats.error && <p className="field-error" role="alert">{portalMessage(chats.error)}</p>}
      {chats.loading && <Loading />}
      {chats.data?.items.length === 0 && (
        <EmptyState art="missing" kind="read" title="No questions yet">Ask about anything in your science textbook.</EmptyState>
      )}
      {chats.data && chats.data.items.length > 0 && (
        <ul className="rows panel">
          {chats.data.items.map((c) => (
            <li key={c.id} className="row">
              <Link className="row-title" href={`/student/ask/${c.id}`}>{c.title}</Link>
              <span className="chip chip--plain">{c.visibility === "class" ? "Teacher can read" : "Private"}</span>
              <span className="meta">{shortDate(c.updated_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </main>
  );
}
