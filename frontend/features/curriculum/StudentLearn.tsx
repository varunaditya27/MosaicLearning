"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useLearningContext } from "@/features/chat/StudentChats";
import Link from "next/link";
import { Glyph, glyphOf } from "@/components/brand/Glyph";
import { FORMAT, shortDate } from "@/features/materials/format";
import { Failed } from "@/components/ui/Failed";
import { Loading } from "@/components/ui/Loading";
import { useAsync } from "@/hooks/useAsync";
import { backend, call } from "@/lib/api/client";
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
      {context.error && <Failed error={context.error} retry={context.reload} />}
      {context.loading && <Loading />}
      {context.data && (
        <CurriculumBrowser startGrade={conceptGrade ?? context.data.grade} startConcept={concept ?? undefined} language={context.data.language}
          onAsk={(c) => router.push(`/student/ask?concept=${c.id}`)} />
      )}
      <OwnMaterial />
    </main>
  );
}

/** What the student made for themselves from the curriculum, newest first. */
function OwnMaterial() {
  const mine = useAsync(() => call(backend.GET("/api/v1/content", { params: { query: { origin: "self_generated", limit: 50 } } })));
  if (mine.error) return <Failed error={mine.error} retry={mine.reload} />;
  if (!mine.data || mine.data.items.length === 0) return null;
  return (
    <section className="panel" aria-labelledby="own-title">
      <h2 id="own-title">Your study material <span className="meta num">({mine.data.items.length})</span></h2>
      <ul className="rows">
        {mine.data.items.map((c) => (
          <li key={c.id} className="row">
            <span className={`glyph-tile glyph-tile--small kind-${FORMAT[c.format].kind}`} aria-hidden="true"><Glyph name={glyphOf(c.format)} /></span>
            <Link className="row-title" href={`/student/learn/materials/${c.id}`}>{c.title}</Link>
            <span className="chip chip--plain">{FORMAT[c.format].label}</span>
            <span className="meta">{shortDate(c.created_at)}</span>
          </li>
        ))}
      </ul>
    </section>
  );
}
