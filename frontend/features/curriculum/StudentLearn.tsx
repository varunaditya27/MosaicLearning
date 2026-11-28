"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useLearningContext } from "@/features/chat/StudentChats";
import { CurriculumBrowser } from "./CurriculumBrowser";

/** The student's view of the curriculum: it opens on their class, and any concept can start a question to Mira. */
export function StudentLearn() {
  const router = useRouter();
  const context = useLearningContext();
  // A link from a chat opens straight on that concept, in its own class.
  const concept = useSearchParams().get("concept");
  const conceptGrade = Number(concept?.match(/^ncert-cls(\d+)-/)?.[1]) || undefined;
  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Learn</h1>
          <p>Every chapter of your science textbook. Pick a topic to see what each idea means and what to learn first.</p>
        </div>
      </div>
      {context.data && (
        <CurriculumBrowser startGrade={conceptGrade ?? context.data.grade} startConcept={concept ?? undefined}
          onAsk={(c) => router.push(`/student/ask?concept=${c.id}`)} />
      )}
    </main>
  );
}
