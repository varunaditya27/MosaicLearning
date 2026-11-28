"use client";

import Link from "next/link";
import { Loading } from "@/components/ui/Loading";
import { EmptyState } from "@/components/ui/EmptyState";
import { shortDate } from "@/features/materials/format";
import { useAsync } from "@/hooks/useAsync";
import { useDocumentTitle } from "@/hooks/useDocumentTitle";
import { backend, call } from "@/lib/api/client";
import { portalMessage } from "@/lib/copy";
import { Thread } from "./ChatThread";

/** The questions students chose to share with this class, newest first. Private chats never appear. */
export function ClassChats({ classId }: { classId: string }) {
  const chats = useAsync(() => call(backend.GET("/api/v1/teacher/classes/{class_id}/conversations", { params: { path: { class_id: classId }, query: { limit: 50 } } })));
  return (
    <section aria-labelledby="chats-title" className="panel">
      <h2 id="chats-title">Questions to Mira</h2>
      {chats.error && <p className="field-error" role="alert">{portalMessage(chats.error)}</p>}
      {chats.loading && <Loading />}
      {chats.data?.items.length === 0 && <p className="meta">No shared questions yet.</p>}
      {chats.data && chats.data.items.length > 0 && (
        <ul className="rows">
          {chats.data.items.map((c) => (
            <li key={c.id} className="row">
              <Link className="row-title" href={`/teacher/classes/${classId}/chats/${c.id}`}>{c.title}</Link>
              <span className="chip chip--plain">{c.student_name}</span>
              <span className="meta">{shortDate(c.updated_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}

/** One shared chat, read-only. */
export function TeacherChat({ classId, conversationId }: { classId: string; conversationId: string }) {
  const chats = useAsync(() => call(backend.GET("/api/v1/teacher/classes/{class_id}/conversations", { params: { path: { class_id: classId }, query: { limit: 100 } } })));
  const messages = useAsync(() => call(backend.GET("/api/v1/teacher/classes/{class_id}/conversations/{conversation_id}/messages",
    { params: { path: { class_id: classId, conversation_id: conversationId }, query: { limit: 100 } } })));
  const chat = chats.data?.items.find((c) => c.id === conversationId);
  useDocumentTitle(chat?.title);

  if (messages.error) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" kind="read" role="alert" title="This chat is not shared"
          actions={<Link className="btn btn--secondary" href={`/teacher/classes/${classId}`}>Back to the class</Link>}>{portalMessage(messages.error)}</EmptyState>
      </main>
    );
  }
  if (!messages.data) return <main id="main" className="container page"><Loading /></main>;
  return (
    <main id="main" className="container page chat-page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href={`/teacher/classes/${classId}`}>Class</Link> / Questions to Mira</p>
          <h1>{chat?.title ?? "Shared chat"}</h1>
        </div>
        {chat && <span className="chip chip--plain">{chat.student_name}</span>}
      </div>
      <Thread messages={messages.data.items} />
    </main>
  );
}
