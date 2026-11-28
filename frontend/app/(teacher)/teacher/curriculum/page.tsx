import type { Metadata } from "next";
import { CurriculumBrowser } from "@/features/curriculum/CurriculumBrowser";

export const metadata: Metadata = { title: "Curriculum" };

export default function Page() {
  return (
    <main id="main" className="container page">
      <div className="page-head">
        <div>
          <h1>Curriculum</h1>
          <p>Science for classes 6 to 10, chapter by chapter, with what each idea builds on. Students see the same map.</p>
        </div>
      </div>
      <CurriculumBrowser />
    </main>
  );
}
