"use client";

import Link from "next/link";
import { Loading } from "@/components/ui/Loading";
import { initials } from "@/features/auth/AccountMenu";
import { EmptyState } from "@/components/ui/EmptyState";
import { Failed } from "@/components/ui/Failed";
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
      <div>
        <h2 id="chats-title">Students&apos; questions to Mira</h2>
        <p className="meta">Chats your students chose to share with this class. Private chats are never shown.</p>
      </div>
      {chats.error && <Failed error={chats.error} retry={chats.reload} />}
      {chats.loading && <Loading />}
      {chats.data?.items.length === 0 && <p className="meta">No shared questions yet.</p>}
      {chats.data && chats.data.items.length > 0 && (
        <ul className="rows">
          {chats.data.items.map((c) => (
            <li key={c.id} className="row chat-row">
              <span className="avatar kind-practice" aria-hidden="true">{initials(c.student_name)}</span>
              <span className="chat-row__who">{c.student_name}</span>
              <Link className="row-title" href={`/teacher/classes/${classId}/chats/${c.id}`}>{c.title}</Link>
              <span className="meta num">{c.message_count} {c.message_count === 1 ? "message" : "messages"}</span>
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

  // Only a missing chat means it is not shared; anything else is a failure worth trying again.
  if (messages.error && messages.error.code !== "not_found") {
    return <main id="main" className="container page"><Failed error={messages.error} retry={messages.reload} /></main>;
  }
  if (messages.error) {
    return (
      <main id="main" className="container page">
        <EmptyState art="missing" kind="read" role="alert" title="This chat is not shared with you"
          actions={<Link className="btn btn--secondary" href={`/teacher/classes/${classId}`}>Back to the class</Link>}>{portalMessage(messages.error)}</EmptyState>
      </main>
    );
  }
  if (!messages.data) return <main id="main" className="container page"><Loading /></main>;
  return (
    <main id="main" className="container page chat-page">
      <div className="page-head">
        <div>
          <p className="meta"><Link href={`/teacher/classes/${classId}`}>Back to the class</Link> / Shared chat</p>
          <h1>{chat?.title ?? "Shared chat"}</h1>
          {chat && (
            <div className="chat-asker">
              <span className="avatar kind-practice" aria-hidden="true">{initials(chat.student_name)}</span>
              <span>Asked by <strong>{chat.student_name}</strong>. You can read this chat but not reply.</span>
            </div>
          )}
        </div>
      </div>
      <Thread messages={messages.data.items} />
    </main>
  );
}
