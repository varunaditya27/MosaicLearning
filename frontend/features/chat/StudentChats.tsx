"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useRef, useState, type FormEvent } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { Companion } from "@/components/companion/Companion";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Failed } from "@/components/ui/Failed";
import { Loading } from "@/components/ui/Loading";
import { shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { LANGUAGES, portalMessage } from "@/lib/copy";
import { conceptName } from "./Answer";

const PRIVATE = "private";
/** Starting points, so the box is never blank. Each is answered by a chapter of the class 6 to 10 books. */
const EXAMPLES = ["Why do leaves look green?", "How does a magnetic compass work?", "What is the difference between a physical and a chemical change?"];

/** Context from GET /context, or a starting guess when the student has not set one. */
/** Used until the student saves their own: the backend answers 404 while nothing is set (contract). */
export const NO_CONTEXT: Schemas["LearningContext"] = { grade: 7, subject: "science", language: "en" };

export function useLearningContext() {
  return useAsync(() => call(backend.GET("/api/v1/context", {})).catch((e) => {
    if (asApiError(e).code === "not_found") return NO_CONTEXT;
    throw e;
  }));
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
  const [draft, setDraft] = useState("");
  const key = useRef<string | null>(null);

  // A chat whose first question failed to send has no messages; it is not worth listing.
  const asked = chats.data?.items.filter((c) => c.message_count > 0) ?? [];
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
          <p>Ask in English, Hindi, Kannada, Telugu or Tamil. Mira answers from your science textbook and shows the pages.</p>
        </div>
        <Companion mood={busy ? "thinking" : "curious"} className="page-head__companion" />
      </div>

      {classes.error && <Failed error={classes.error} retry={classes.reload} />}
      {context.error && <Failed error={context.error} retry={context.reload} />}
      {!classes.error && !context.error && !(context.data && classes.data) && <div className="skeleton" aria-busy="true" aria-label="Loading" />}
      {context.data && classes.data && (
        <form className="panel ask-form kind-present" onSubmit={(e) => void ask(e)}>
          <label className="ask-form__label" htmlFor="ask-text">
            {concept ? <>Your question about <strong>{conceptName(concept)}</strong></> : "Your question"}
          </label>
          <textarea id="ask-text" name="text" rows={3} required maxLength={2000} placeholder="Type your question" autoFocus
            value={draft} onChange={(e) => { setDraft(e.target.value); key.current = null; }} />
          {!draft && !concept && (
            <div className="ask-form__examples">
              <span className="meta">Or start with</span>
              {EXAMPLES.map((q) => <button key={q} type="button" className="curr__concept" onClick={() => setDraft(q)}>{q}</button>)}
            </div>
          )}
          <div className="ask-form__row">
            <div className="field">
              <label htmlFor="ask-where">Who can read it</label>
              <select id="ask-where" value={place} onChange={(e) => setWhere(e.target.value)}>
                {classes.data.items.map((c) => <option key={c.id} value={c.id}>Me and my teacher in {c.name}</option>)}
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
              <label htmlFor="ask-lang">Mira answers in</label>
              <select id="ask-lang" name="language" defaultValue={context.data.language}>
                {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
            </div>
            <Button type="submit" variant="kind" busy={busy} disabled={!draft.trim()}>{busy ? "Asking…" : "Ask Mira"}</Button>
          </div>
          {cls && <p className="notice-line"><Glyph name="eye" className="inline-glyph" /> Your teacher can read this chat and sees your name. You can make it private at any time.</p>}
          {error && <p className="field-error" role="alert">{error}</p>}
        </form>
      )}

      {chats.error && <Failed error={chats.error} retry={chats.reload} />}
      {chats.loading && <Loading />}
      {chats.data && asked.length === 0 && (
        <EmptyState art="missing" kind="read" title="No questions yet">Your chats with Mira will be kept here, so you can come back to them.</EmptyState>
      )}
      {asked.length > 0 && (
        <section className="panel" aria-labelledby="chats-title">
          <h2 id="chats-title">Your questions <span className="meta num">({asked.length})</span></h2>
          <ul className="rows">
            {asked.map((c) => (
              <li key={c.id} className="row chat-row">
                <span className="glyph-tile glyph-tile--small kind-read" aria-hidden="true"><Glyph name="chat" /></span>
                <Link className="row-title" href={`/student/ask/${c.id}`}>{c.title}</Link>
                <span className="chip chip--plain">
                  <Glyph name={c.visibility === "class" ? "eye" : "lock"} /> {c.visibility === "class" ? "Teacher can read" : "Only me"}
                </span>
                <span className="meta num">{c.message_count} {c.message_count === 1 ? "message" : "messages"}</span>
                <span className="meta">{shortDate(c.updated_at)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </main>
  );
}
