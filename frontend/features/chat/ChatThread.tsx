"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Failed } from "@/components/ui/Failed";
import { Loading } from "@/components/ui/Loading";
import { JobProgress, type Outcome } from "@/features/jobs/JobProgress";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { errorMessage, LANGUAGES, portalMessage } from "@/lib/copy";
import { Answer } from "./Answer";
import { useLearningContext } from "@/hooks/useLearningContext";

export const ANSWER_STEPS = [
  { stage: "curriculum" as const, label: "Finding it in your textbook" },
  { stage: "content" as const, label: "Writing the answer" },
  { stage: "review" as const, label: "Checking it" },
];

/** Messages, oldest first, as either side of the conversation. */
export function Thread({ messages, onAskAnyway, conceptHref }: {
  messages: Schemas["Message"][]; onAskAnyway?: () => void; conceptHref?: (id: string) => string;
}) {
  const lastReply = [...messages].reverse().find((m) => m.role === "assistant");
  return (
    <ol className="chat">
      {messages.map((m) => (
        <li key={m.id} className={m.role === "user" ? "chat__mine" : "chat__mira"}>
          {m.role === "user" ? <p className="bubble bubble--user">{m.text}</p>
            : <Answer material={m.material} onAskAnyway={m === lastReply ? onAskAnyway : undefined} conceptHref={conceptHref} />}
        </li>
      ))}
    </ol>
  );
}

export function ChatThread({ conversationId }: { conversationId: string }) {
  const router = useRouter();
  const [jobId, setJobId] = useState<string | null>(useSearchParams().get("job"));
  // Reopening the chat while Mira is still answering picks her progress up again.
  useEffect(() => {
    if (jobId) return;
    let live = true;
    fetch("/api/v1/my-jobs?limit=20", { credentials: "same-origin" })
      .then((r) => (r.ok ? r.json() : { items: [] }))
      .then(({ items }: { items: Schemas["Job"][] }) => {
        const running = items.find((j) => j.conversation_id === conversationId && (j.status === "queued" || j.status === "running"));
        if (live && running) setJobId(running.id);
      }, () => undefined);
    return () => { live = false; };
    // Only on opening the chat; later jobs are started from this page and set here directly.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [conversationId]);
  const conv = useAsync(() => call(backend.GET("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId } } })));
  const messages = useAsync(() => call(backend.GET("/api/v1/conversations/{conversation_id}/messages", { params: { path: { conversation_id: conversationId }, query: { limit: 100 } } })));
  const context = useLearningContext();
  const [language, setLanguage] = useState<Schemas["Language"] | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [changing, setChanging] = useState(false);
  const key = useRef<string | null>(null);
  useDocumentTitle(conv.data?.title);
  // A follow-up continues in the language of the last answer unless the student picks another.
  const lastAnswer = [...(messages.data?.items ?? [])].reverse().find((m) => m.role === "assistant");
  const lang = language ?? lastAnswer?.material?.output_language ?? context.data?.language ?? "en";
  const reloadMessages = messages.reload;
  const reloadConv = conv.reload;

  const ended = useCallback((o: Outcome) => {
    setJobId(null);
    key.current = null;
    if (o.status === "failed") setNote(errorMessage(o.error));
    if (o.status === "cancelled") setNote("You stopped Mira. Ask again whenever you like.");
    router.replace(`/student/ask/${conversationId}`);
    reloadMessages();
    reloadConv();
  }, [conversationId, reloadMessages, reloadConv, router]);

  async function send(text: string, allowUngrounded = false) {
    setNote(null);
    key.current ??= crypto.randomUUID();
    try {
      const job = await call(backend.POST("/api/v1/conversations/{conversation_id}/messages", {
        params: { path: { conversation_id: conversationId }, header: { ...CSRF, "Idempotency-Key": key.current } },
        body: { text, output_language: lang, allow_ungrounded: allowUngrounded },
      }));
      setJobId(job.id);
      reloadMessages();
    } catch (e) {
      key.current = null;
      setNote(portalMessage(asApiError(e), { conflict: "Mira is still answering your last question. Wait for her reply, or press Stop." }));
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const text = String(new FormData(form).get("text")).trim();
    if (text) void send(text).then(() => form.reset());
  }

  async function change(run: () => Promise<unknown>) {
    setNote(null);
    setChanging(true);
    try {
      await run();
    } catch (e) {
      setNote(portalMessage(asApiError(e)));
    } finally {
      setChanging(false);
    }
  }

  const share = (visibility: "class" | "private") => change(async () => {
    await call(backend.PATCH("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId }, header: CSRF }, body: { visibility } }));
    reloadConv();
  });

  const remove = () => change(async () => {
    await call(backend.DELETE("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId }, header: CSRF } }));
    router.replace("/student/ask");
  });

  if (messages.error && !conv.error) {
    return <main id="main" className="container page"><Failed error={messages.error} retry={messages.reload} /></main>;
  }
  if (conv.error) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" mood="unsure" kind="read" role="alert" title="We could not open this chat"
          actions={<>{conv.error.code !== "not_found" && <Button onClick={conv.reload}>Try again</Button>}<Link className="btn btn--secondary" href="/student/ask">Back to my questions</Link></>}>
          {portalMessage(conv.error, { not_found: "This chat was deleted, or it is not yours." })}
        </EmptyState>
      </main>
    );
  }
  if (!conv.data || !messages.data) return <main id="main" className="container page"><Loading /></main>;
  const items = messages.data.items;
  const lastQuestion = [...items].reverse().find((m) => m.role === "user");

  return (
    <main id="main" className="container page chat-page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href="/student/ask">Ask Mira</Link> / This chat</p>
          <h1>{conv.data.title}</h1>
          <div className="lib-facts">
            <span className="chip kind-practice">Class {conv.data.grade}</span>
            <span className="chip chip--plain">{conv.data.message_count} {conv.data.message_count === 1 ? "message" : "messages"}</span>
          </div>
        </div>
        <span className="actions">
          {conv.data.class_id && (
            <div className="tabs-pill" role="group" aria-label="Who can read this chat">
              <button type="button" disabled={changing} aria-pressed={conv.data.visibility === "class"} onClick={() => void share("class")}><Glyph name="eye" className="inline-glyph" /> Teacher can read</button>
              <button type="button" disabled={changing} aria-pressed={conv.data.visibility === "private"} onClick={() => void share("private")}><Glyph name="lock" className="inline-glyph" /> Only me</button>
            </div>
          )}
          {confirmDelete ? (
            <>
              <span className="meta">Delete this chat? Your teacher will not see it either.</span>
              <Button small variant="primary" busy={changing} onClick={() => void remove()}>{changing ? "Deleting…" : "Delete"}</Button>
              <Button small disabled={changing} onClick={() => setConfirmDelete(false)}>Keep it</Button>
            </>
          ) : <Button small onClick={() => setConfirmDelete(true)}><Glyph name="trash" className="inline-glyph" /> Delete chat</Button>}
        </span>
      </div>
      {conv.data.visibility === "class" && (
        <p className="notice-line"><Glyph name="eye" className="inline-glyph" /> Your teacher can read this chat and sees your name. Choose &ldquo;Only me&rdquo; to keep it private.</p>
      )}

      <Thread messages={items} conceptHref={(id) => `/student/learn?concept=${id}`}
        onAskAnyway={!jobId && lastQuestion?.text ? () => void send(lastQuestion.text!, true) : undefined} />
      {jobId && <JobProgress jobId={jobId} steps={ANSWER_STEPS} onEnd={ended} />}
      {note && <p className="field-error" role="alert">{note}</p>}

      <form className="chat__composer kind-present" onSubmit={submit}>
        <label className="visually-hidden" htmlFor="chat-text">Your next question</label>
        <textarea id="chat-text" name="text" rows={2} required maxLength={2000} placeholder="Ask Mira something else about this" disabled={!!jobId}
          onChange={() => { key.current = null; }} />
        <label className="visually-hidden" htmlFor="chat-lang">Mira answers in</label>
        <select id="chat-lang" value={lang} onChange={(e) => setLanguage(e.target.value as Schemas["Language"])}>
          {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
        </select>
        <Button type="submit" variant="kind" disabled={!!jobId}>Ask</Button>
      </form>
    </main>
  );
}
