import type { Metadata } from "next";
import { CurriculumBrowser } from "@/features/curriculum/CurriculumBrowser";

export const metadata: Metadata = { title: "Curriculum" };

export default function Page() {
  return (
    <main id="main" className="container page">
      <div className="page-head"><h1>Curriculum</h1></div>
      <CurriculumBrowser />
    </main>
  );
}
