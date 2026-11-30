import type { Metadata } from "next";
import { Suspense } from "react";
import { StudentChats } from "@/features/chat/StudentChats";

export const metadata: Metadata = { title: "Ask Mira" };

export default function Page() {
  return <Suspense><StudentChats /></Suspense>;
}
