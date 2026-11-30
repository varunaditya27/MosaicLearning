import type { Metadata } from "next";
import { Suspense } from "react";
import { ChatThread } from "@/features/chat/ChatThread";

export const metadata: Metadata = { title: "Chat" };

export default async function Page({ params }: { params: Promise<{ conversationId: string }> }) {
  const { conversationId } = await params;
  return <Suspense><ChatThread conversationId={conversationId} /></Suspense>;
}
