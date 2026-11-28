"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { EmptyState } from "@/components/ui/EmptyState";
import { Loading } from "@/components/ui/Loading";
import { JobProgress, type Outcome } from "@/features/jobs/JobProgress";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { errorMessage, LANGUAGES, portalMessage } from "@/lib/copy";
import { Answer } from "./Answer";
import { useLearningContext } from "./StudentChats";

export const ANSWER_STEPS = [
  { stage: "curriculum" as const, label: "Finding it in your textbook" },
  { stage: "content" as const, label: "Writing the answer" },
  { stage: "review" as const, label: "Checking it" },
];

/** Messages, oldest first, as either side of the conversation. */
export function Thread({ messages, onAskAnyway }: { messages: Schemas["Message"][]; onAskAnyway?: () => void }) {
  const lastReply = [...messages].reverse().find((m) => m.role === "assistant");
  return (
    <ol className="chat">
      {messages.map((m) => (
        <li key={m.id} className={m.role === "user" ? "chat__mine" : "chat__mira"}>
          {m.role === "user" ? <p className="bubble bubble--user">{m.text}</p>
            : <Answer material={m.material} onAskAnyway={m === lastReply ? onAskAnyway : undefined} />}
        </li>
      ))}
    </ol>
  );
}

export function ChatThread({ conversationId }: { conversationId: string }) {
  const router = useRouter();
  const [jobId, setJobId] = useState<string | null>(useSearchParams().get("job"));
  const conv = useAsync(() => call(backend.GET("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId } } })));
  const messages = useAsync(() => call(backend.GET("/api/v1/conversations/{conversation_id}/messages", { params: { path: { conversation_id: conversationId }, query: { limit: 100 } } })));
  const context = useLearningContext();
  const [language, setLanguage] = useState<Schemas["Language"] | null>(null);
  const [note, setNote] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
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
    if (o.status === "cancelled") setNote("Stopped. Ask again whenever you like.");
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
      setNote(portalMessage(asApiError(e), { conflict: "Mira is still answering. Wait for her reply." }));
    }
  }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const text = String(new FormData(form).get("text")).trim();
    if (text) void send(text).then(() => form.reset());
  }

  async function share(visibility: "class" | "private") {
    await call(backend.PATCH("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId }, header: CSRF }, body: { visibility } }));
    reloadConv();
  }

  async function remove() {
    await call(backend.DELETE("/api/v1/conversations/{conversation_id}", { params: { path: { conversation_id: conversationId }, header: CSRF } }));
    router.replace("/student/ask");
  }

  if (conv.error) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" mood="unsure" kind="read" role="alert" title="We could not open this chat"
          actions={<Link className="btn btn--secondary" href="/student/ask">Back to my questions</Link>}>{portalMessage(conv.error)}</EmptyState>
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
          <p className="meta"><Link href="/student/ask">Ask Mira</Link> / Chat</p>
          <h1>{conv.data.title}</h1>
        </div>
        <span className="actions">
          {conv.data.class_id && (
            <div className="tabs-pill" role="group" aria-label="Who can read this chat">
              <button type="button" aria-pressed={conv.data.visibility === "class"} onClick={() => void share("class")}>Teacher can read</button>
              <button type="button" aria-pressed={conv.data.visibility === "private"} onClick={() => void share("private")}>Only me</button>
            </div>
          )}
          {confirmDelete ? (
            <>
              <Button small variant="primary" onClick={() => void remove()}>Delete for everyone</Button>
              <Button small onClick={() => setConfirmDelete(false)}>Keep</Button>
            </>
          ) : <Button small onClick={() => setConfirmDelete(true)}>Delete</Button>}
        </span>
      </div>
      {conv.data.visibility === "class" && <p className="meta">Your teacher can read this chat, with your name.</p>}

      <Thread messages={items} onAskAnyway={!jobId && lastQuestion?.text ? () => void send(lastQuestion.text!, true) : undefined} />
      {jobId && <JobProgress jobId={jobId} steps={ANSWER_STEPS} onEnd={ended} />}
      {note && <p className="field-error" role="alert">{note}</p>}

      <form className="chat__composer kind-present" onSubmit={submit}>
        <label className="visually-hidden" htmlFor="chat-text">Ask a follow-up</label>
        <textarea id="chat-text" name="text" rows={2} required maxLength={2000} placeholder="Ask a follow-up" disabled={!!jobId}
          onChange={() => { key.current = null; }} />
        <label className="visually-hidden" htmlFor="chat-lang">Answer in</label>
        <select id="chat-lang" value={lang} onChange={(e) => setLanguage(e.target.value as Schemas["Language"])}>
          {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
        </select>
        <Button type="submit" variant="kind" disabled={!!jobId}>Ask</Button>
      </form>
    </main>
  );
}
