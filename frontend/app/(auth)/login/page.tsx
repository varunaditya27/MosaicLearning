import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthForm } from "@/features/auth/AuthForm";

export const metadata: Metadata = { title: "Sign in" };

export default function Page() {
  return <Suspense fallback={null}><AuthForm mode="login" /></Suspense>;
}
