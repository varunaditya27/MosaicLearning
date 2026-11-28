import type { Metadata } from "next";
import { Suspense } from "react";
import { StudentLearn } from "@/features/curriculum/StudentLearn";

export const metadata: Metadata = { title: "Learn" };

export default function Page() {
  return <Suspense><StudentLearn /></Suspense>;
}
