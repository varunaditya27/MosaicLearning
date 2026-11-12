"use client";

import { useRouter } from "next/navigation";
import { useRef, useState, type DragEvent, type FormEvent } from "react";
import { api, errorMessage, type Language } from "@/lib/api";
import { LANGUAGES } from "@/lib/format";
import { PageHeader } from "./PageHeader";
import { Alert, Button, Card, cx, Field, inputClass, Spinner } from "./ui";

const ACCEPT = ".mp3,.m4a,.wav,.ogg,.flac,.webm";
const EXTENSIONS = ["mp3", "m4a", "wav", "ogg", "flac", "webm"];
const MAX_BYTES = 200 * 1024 * 1024;

function size(bytes: number) {
  return bytes > 1024 * 1024 ? `${(bytes / 1024 / 1024).toFixed(1)} MB` : `${Math.ceil(bytes / 1024)} KB`;
}

export function NewLectureForm() {
  const router = useRouter();
  const input = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [dragging, setDragging] = useState(false);
  const [title, setTitle] = useState("");
  const [model, setModel] = useState<"english" | "indic">("english");
  const [language, setLanguage] = useState<Language>("en");
  const [engine, setEngine] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const pick = (f: File | undefined | null) => {
    if (!f) return;
    const ext = f.name.split(".").pop()?.toLowerCase() ?? "";
    if (!EXTENSIONS.includes(ext)) return setError("Upload mp3, m4a, wav, ogg, flac or webm audio.");
    if (f.size > MAX_BYTES) return setError("Audio files are limited to 200 MB.");
    setError(null);
    setFile(f);
    if (!title) setTitle(f.name.replace(/\.[^.]+$/, "").slice(0, 120));
  };

  const chooseModel = (m: "english" | "indic") => {
    setModel(m);
    setLanguage(m === "english" ? "en" : "hi");
    setEngine("");
  };

  const onDrop = (e: DragEvent) => {
    e.preventDefault();
    setDragging(false);
    pick(e.dataTransfer.files?.[0]);
  };

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    if (!file) return setError("Choose an audio file first.");
    const form = new FormData();
    form.set("audio", file);
    form.set("title", title);
    form.set("model", model);
    form.set("language", language);
    if (engine) form.set("engine", engine);
    setSubmitting(true);
    setError(null);
    try {
      const lecture = await api.createLecture(form);
      router.push(`/lectures/${lecture.id}`);
    } catch (err) {
      setError(errorMessage(err));
      setSubmitting(false);
    }
  };

  return (
    <>
      <PageHeader crumbs={[{ label: "Workspace", href: "/" }, { label: "Lectures", href: "/" }, { label: "New lecture" }]} />
      <div className="mb-7">
        <h1 className="text-[26px] font-semibold tracking-tight">Upload a lecture</h1>
        <p className="mt-1 text-[15px] text-muted">Transcription starts right away. Nothing is generated until you review the transcript.</p>
      </div>
      <form onSubmit={submit} className="grid items-start gap-8 lg:grid-cols-[1fr_360px]">
        <Card title="Recording">
          <div className="space-y-5 p-5">
            <div
              onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
              onDragLeave={() => setDragging(false)}
              onDrop={onDrop}
              onClick={() => input.current?.click()}
              onKeyDown={(e) => (e.key === "Enter" || e.key === " ") && input.current?.click()}
              role="button"
              tabIndex={0}
              aria-label="Choose an audio file"
              className={cx(
                "flex cursor-pointer flex-col items-center justify-center rounded-[20px] border-2 border-dashed px-6 py-14 text-center transition",
                dragging ? "border-accent bg-accent-soft" : "border-line hover:border-accent/60 hover:bg-surface-2/60",
              )}
            >
              <div className="mb-3 grid size-11 place-items-center rounded-full bg-accent-soft text-accent-text">
                <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
                  <path d="M12 3a3 3 0 00-3 3v6a3 3 0 006 0V6a3 3 0 00-3-3zM5 11a7 7 0 0014 0M12 18v3" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
              </div>
              {file ? (
                <>
                  <p className="text-sm font-medium">{file.name}</p>
                  <p className="mt-0.5 text-xs text-muted">{size(file.size)} · click to replace</p>
                </>
              ) : (
                <>
                  <p className="text-sm font-medium"><span className="text-accent">Click to upload</span> or drag and drop</p>
                  <p className="mt-0.5 text-xs text-muted">MP3, M4A, WAV, OGG, FLAC or WEBM · up to 200 MB, 90 minutes</p>
                </>
              )}
              <input ref={input} type="file" accept={ACCEPT} className="sr-only" onChange={(e) => pick(e.target.files?.[0])} />
            </div>

            <Field label="Title" htmlFor="title">
              <input id="title" className={inputClass} value={title} maxLength={120}
                onChange={(e) => setTitle(e.target.value)} placeholder="e.g. Photosynthesis, part 1" />
            </Field>
          </div>
        </Card>

        <div className="space-y-6">
          <Card title="Transcription">
            <div className="space-y-5 p-5">
              <fieldset className="space-y-1.5">
                <legend className="text-sm font-medium">Lecture language</legend>
                <div className="grid grid-cols-2 gap-1 rounded-full bg-surface-2 p-1">
                  {([["english", "English"], ["indic", "Indian language"]] as const).map(([id, label]) => (
                    <button key={id} type="button" onClick={() => chooseModel(id)} aria-pressed={model === id}
                      className={cx("rounded-full px-3 py-2 text-sm font-medium transition",
                        model === id ? "bg-surface text-ink shadow-sm" : "text-muted hover:text-ink")}>
                      {label}
                    </button>
                  ))}
                </div>
              </fieldset>

              {model === "indic" && (
                <Field label="Language" htmlFor="language">
                  <select id="language" className={inputClass} value={language} onChange={(e) => setLanguage(e.target.value as Language)}>
                    {LANGUAGES.filter((l) => l.id !== "en").map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
                  </select>
                </Field>
              )}

              {model === "indic" && (
                <details className="group text-sm">
                  <summary className="cursor-pointer text-muted hover:text-ink">Advanced</summary>
                  <div className="mt-3">
                    <Field label="Engine override" htmlFor="engine" hint="Developer setting. Leave on default unless you are comparing engines.">
                      <select id="engine" className={inputClass} value={engine} onChange={(e) => setEngine(e.target.value)}>
                        <option value="">Default</option>
                        <option value="indic-conformer">indic-conformer</option>
                        <option value="indic-whisper">indic-whisper</option>
                        <option value="audiox-south">audiox-south</option>
                      </select>
                    </Field>
                  </div>
                </details>
              )}
            </div>
          </Card>

          {error && <Alert tone="red" title="Cannot upload">{error}</Alert>}

          <Button type="submit" className="w-full py-3 text-[15px]" disabled={submitting || !file}>
            {submitting ? <><Spinner />Uploading</> : "Upload and transcribe"}
          </Button>
        </div>
      </form>
    </>
  );
}
