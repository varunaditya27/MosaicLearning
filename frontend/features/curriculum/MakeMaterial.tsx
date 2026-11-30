"use client";

import { useRouter } from "next/navigation";
import { useCallback, useRef, useState } from "react";
import { Glyph, type GlyphName } from "@/components/brand/Glyph";
import { useSession } from "@/features/auth/session";
import { JobProgress, type Outcome } from "@/features/jobs/JobProgress";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { errorMessage, LANGUAGES, portalMessage, type Kind } from "@/lib/copy";

type Fmt = "notes" | "explanation" | "quiz" | "slides";
const FORMATS: { id: Fmt; label: string; hint: string; glyph: GlyphName; kind: Kind }[] = [
  { id: "notes", label: "Notes", hint: "Terms and facts to revise", glyph: "notes", kind: "read" },
  { id: "explanation", label: "Explanation", hint: "Why and how, with an example", glyph: "explanation", kind: "read" },
  { id: "quiz", label: "Quiz", hint: "5 questions with reasons", glyph: "quiz", kind: "practice" },
  { id: "slides", label: "Slides", hint: "A short deck to study from", glyph: "slides", kind: "present" },
];
const STEPS = [
  { stage: "curriculum" as const, label: "Reading the textbook" },
  { stage: "content" as const, label: "Writing" },
  { stage: "review" as const, label: "Checking it" },
];

/** Make notes, an explanation, a quiz or slides about one concept. A student's opens when ready; a teacher's goes to their review queue. */
export function MakeMaterial({ concept, language }: { concept: Schemas["concept"]; language: Schemas["Language"] }) {
  const { user } = useSession();
  const router = useRouter();
  const [lang, setLang] = useState(language);
  const [job, setJob] = useState<{ id: string; fmt: Fmt } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState<Fmt | null>(null);
  const key = useRef<{ fmt: Fmt; lang: string; value: string } | null>(null);

  async function make(fmt: Fmt) {
    setError(null);
    setStarting(fmt);
    // One key per choice: pressing the same button again (after a failure) retries, a different choice is new.
    if (key.current?.fmt !== fmt || key.current.lang !== lang) key.current = { fmt, lang, value: crypto.randomUUID() };
    const body = { concept_id: concept.id, grade: concept.grade, subject: concept.subject, output_language: lang };
    const params = { header: { ...CSRF, "Idempotency-Key": key.current.value } };
    try {
      const started = await call(
        fmt === "quiz" ? backend.POST("/api/v1/generate/quiz", { params, body: { ...body, question_count: 5 } })
          : fmt === "notes" ? backend.POST("/api/v1/generate/notes", { params, body })
            : fmt === "slides" ? backend.POST("/api/v1/generate/slides", { params, body })
              : backend.POST("/api/v1/generate/explanation", { params, body }),
      );
      setJob({ id: started.id, fmt });
    } catch (e) {
      setError(portalMessage(asApiError(e)));
    } finally {
      setStarting(null);
    }
  }

  const ended = useCallback(async (o: Outcome) => {
    setJob(null);
    key.current = null;
    if (o.status === "failed") return setError(errorMessage(o.error));
    if (o.status === "cancelled") return setError("Stopped. Nothing was made.");
    if (o.result.kind !== "content") return;
    const contentId = o.result.items[0].content_id;
    if (user?.role === "student") return router.push(`/student/learn/materials/${contentId}`);
    // The material is made either way; if its review cannot be found, the queue still lists it.
    const pending = await call(backend.GET("/api/v1/teacher/reviews", { params: { query: { status: "pending", limit: 100 } } })).catch(() => null);
    const review = pending?.items.find((r) => r.content_id === contentId);
    router.push(review ? `/teacher/reviews/${review.id}` : "/teacher/reviews");
  }, [router, user?.role]);

  return (
    <div className="make">
      <div className="make__head">
        <h3>Make study material</h3>
        <label className="visually-hidden" htmlFor="make-lang">Language</label>
        <select id="make-lang" value={lang} onChange={(e) => setLang(e.target.value as Schemas["Language"])} disabled={!!job}>
          {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
        </select>
      </div>
      {job ? (
        <JobProgress jobId={job.id} steps={STEPS} onEnd={(o) => void ended(o)} />
      ) : (
        <ul className="make__grid">
          {FORMATS.map((f) => (
            <li key={f.id}>
              <button type="button" className={`make__option kind-${f.kind}`} disabled={!!starting} aria-busy={starting === f.id || undefined} onClick={() => void make(f.id)}>
                <span className="glyph-tile glyph-tile--small" aria-hidden="true"><Glyph name={f.glyph} /></span>
                <span className="make__text"><strong>{f.label}</strong><span>{f.hint}</span></span>
              </button>
            </li>
          ))}
        </ul>
      )}
      <p className="meta">{user?.role === "teacher"
        ? "It goes to your review queue, so you can check it before sharing it with a class."
        : "Made by AI from your textbook, just for you. It takes about half a minute."}</p>
      {error && <p className="field-error" role="alert">{error}</p>}
    </div>
  );
}
