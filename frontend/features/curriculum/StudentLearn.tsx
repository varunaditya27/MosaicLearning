"use client";

import { useRouter } from "next/navigation";
import { useLearningContext } from "@/features/chat/StudentChats";
import { CurriculumBrowser } from "./CurriculumBrowser";

/** The student's view of the curriculum: it opens on their class, and any concept can start a question to Mira. */
export function StudentLearn() {
  const router = useRouter();
  const context = useLearningContext();
  return (
    <main id="main" className="container page">
      <div className="page-head"><h1>Learn</h1></div>
      {context.data && <CurriculumBrowser startGrade={context.data.grade} onAsk={(c) => router.push(`/student/ask?concept=${c.id}`)} />}
    </main>
  );
}
