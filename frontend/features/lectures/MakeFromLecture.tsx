"use client";

import { useRouter } from "next/navigation";
import { useCallback, useRef, useState, type FormEvent } from "react";
import { Button } from "@/components/ui/Button";
import { JobProgress, type Outcome } from "@/features/jobs/JobProgress";
import { useAsync } from "@/hooks/useAsync";
import { backend, call, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { processLecture, type Lecture } from "@/lib/api/lectures";
import { errorMessage, LANGUAGES, portalMessage } from "@/lib/copy";

type Format = Schemas["ProcessLectureRequest"]["formats"][number];
const FORMATS: { id: Format; label: string }[] = [
  { id: "notes", label: "Notes" },
  { id: "explanation", label: "Explanation" },
  { id: "quiz", label: "Quiz" },
  { id: "slides", label: "Slides" },
];
const STEPS = [
  { stage: "curriculum" as const, label: "Reading the textbook" },
  { stage: "content" as const, label: "Writing" },
  { stage: "review" as const, label: "Checking it" },
];

/** Turns a transcribed lecture into drafts for one class. Each format becomes a pending review. */
export function MakeFromLecture({ lecture, onClose }: { lecture: Lecture; onClose: () => void }) {
  const router = useRouter();
  const classes = useAsync(() => call(backend.GET("/api/v1/classes", { params: { query: { limit: 100 } } })));
  const [classId, setClassId] = useState("");
  const [language, setLanguage] = useState<Schemas["Language"]>(lecture.language);
  const [formats, setFormats] = useState<Format[]>(["notes", "quiz"]);
  const [jobId, setJobId] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const key = useRef<{ choice: string; value: string } | null>(null);

  const chosenClass = classId || classes.data?.items[0]?.id || "";

  async function start(event: FormEvent) {
    event.preventDefault();
    setError(null);
    setBusy(true);
    const body = { class_id: chosenClass, output_language: language, formats };
    // One key per choice: pressing Generate again after a failure retries it, a changed choice is new work.
    const choice = JSON.stringify(body);
    if (key.current?.choice !== choice) key.current = { choice, value: crypto.randomUUID() };
    try {
      setJobId((await processLecture(lecture.id, body, key.current.value)).id);
    } catch (e) {
      setError(portalMessage(asApiError(e)));
    } finally {
      setBusy(false);
    }
  }

  const ended = useCallback((o: Outcome) => {
    setJobId(null);
    key.current = null;
    if (o.status === "failed") return setError(errorMessage(o.error));
    if (o.status === "cancelled") return setError("Stopped. Nothing was made.");
    router.push("/teacher/reviews");
  }, [router]);

  const toggle = (id: Format) => setFormats((cur) => (cur.includes(id) ? cur.filter((f) => f !== id) : [...cur, id]));

  if (jobId) return <JobProgress jobId={jobId} steps={STEPS} onEnd={ended} />;

  return (
    <form className="well" onSubmit={(e) => void start(e)}>
      <div className="field">
        <label htmlFor={`mfl-class-${lecture.id}`}>Class</label>
        <select id={`mfl-class-${lecture.id}`} value={chosenClass} onChange={(e) => setClassId(e.target.value)} disabled={!classes.data?.items.length}>
          {classes.data?.items.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
        </select>
        {classes.data?.items.length === 0 && <p className="meta">Create a class first.</p>}
      </div>
      <div className="field">
        <label htmlFor={`mfl-lang-${lecture.id}`}>Language</label>
        <select id={`mfl-lang-${lecture.id}`} value={language} onChange={(e) => setLanguage(e.target.value as Schemas["Language"])}>
          {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
        </select>
      </div>
      <fieldset className="field choices">
        <legend>What to create</legend>
        {FORMATS.map((f) => (
          <label key={f.id} className="choice choice--plain">
            <input type="checkbox" checked={formats.includes(f.id)} onChange={() => toggle(f.id)} />
            <span className="choice-name">{f.label}</span>
          </label>
        ))}
      </fieldset>
      {error && <p className="field-error" role="alert">{error}</p>}
      <div className="actions">
        <Button type="submit" variant="primary" small busy={busy} disabled={!chosenClass || formats.length === 0}>{busy ? "Starting…" : "Generate"}</Button>
        <Button small disabled={busy} onClick={onClose}>Cancel</Button>
      </div>
    </form>
  );
}
