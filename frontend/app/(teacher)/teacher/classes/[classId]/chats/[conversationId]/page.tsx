import type { Metadata } from "next";
import { TeacherChat } from "@/features/chat/ClassChats";

export const metadata: Metadata = { title: "Shared chat" };

export default async function Page({ params }: { params: Promise<{ classId: string; conversationId: string }> }) {
  const { classId, conversationId } = await params;
  return <TeacherChat classId={classId} conversationId={conversationId} />;
}
