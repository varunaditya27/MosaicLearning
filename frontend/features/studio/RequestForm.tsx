"use client";

import { Glyph } from "@/components/brand/Glyph";
import { useId, useRef, useState } from "react";
import type { ApiError, Format, Health, JobRequest, Language } from "@/lib/api/engine";
import { FORMATS, KIND, LANGUAGES, errorMessage, slugify } from "@/lib/copy";

const MAX_FILE_BYTES = 2_000_000;
const GRADES = Array.from({ length: 12 }, (_, i) => i + 1);

interface Props {
  health: Health | null;
  busy: boolean;
  selected: Format[];
  onSelect: (formats: Format[]) => void;
  onSubmit: (request: JobRequest) => void;
  serverError: ApiError | null;
  transcript: string;
  onTranscriptChange: (text: string) => void;
  lectureSelected: boolean;
  onSaveTranscript: () => void;
  savingTranscript: boolean;
  transcriptMessage: string | null;
}

export function RequestForm({ health, busy, selected, onSelect, onSubmit, serverError, transcript, onTranscriptChange,
  lectureSelected, onSaveTranscript, savingTranscript, transcriptMessage }: Props) {
  const uid = useId();
  const [grade, setGrade] = useState(6);
  const [subject, setSubject] = useState("");
  const [language, setLanguage] = useState<Language>("en");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const fileInput = useRef<HTMLInputElement>(null);

  const maxChars = health?.max_transcript_chars ?? 100_000;
  const videoBlocked = language !== "en";
  const narratorMissing = health !== null && !health.kokoro_files;
  const isBlocked = (id: Format) =>
    (id === "animation" || id === "narrated_video") && (videoBlocked || (id === "narrated_video" && narratorMissing));
  const effective = selected.filter((f) => !isBlocked(f));

  function changeLanguage(next: Language) {
    setLanguage(next);
    if (next !== "en") onSelect(selected.filter((f) => f !== "animation" && f !== "narrated_video"));
  }

  function toggle(id: Format, on: boolean) {
    onSelect(FORMATS.map((f) => f.id).filter((f) => (f === id ? on : selected.includes(f))));
  }

  async function loadFile(file: File | undefined) {
    if (!file) return;
    if (file.size > MAX_FILE_BYTES) {
      setErrors((e) => ({ ...e, transcript: "That file is too large. Use a plain text file under 2 MB." }));
      return;
    }
    const text = (await file.text()).trim();
    onTranscriptChange(text);
    setErrors((e) => ({ ...e, transcript: "" }));
  }

  function submit(event: React.FormEvent) {
    event.preventDefault();
    const found: Record<string, string> = {};
    if (!transcript.trim()) found.transcript = "Add the lecture text first: paste it, or load a text file.";
    else if (transcript.length > maxChars) found.transcript = `The lecture text is too long. The limit is ${maxChars.toLocaleString("en-US")} characters.`;
    const slug = slugify(subject);
    if (!slug) found.subject = "Enter the subject, for example science.";
    if (effective.length === 0) found.formats = "Choose at least one thing to create.";
    setErrors(found);
    const first = Object.keys(found)[0];
    if (first) {
      document.getElementById(`${uid}-${first}`)?.focus();
      return;
    }
    onSubmit({ transcript_text: transcript, grade, subject: slug, output_language: language, formats: effective });
  }

  const err = (key: string) => (errors[key] ? { "aria-invalid": true, "aria-describedby": `${uid}-${key}-err` } : {});
  const message = (key: string) =>
    errors[key] ? <p className="field-error" id={`${uid}-${key}-err`}>{errors[key]}</p> : null;

  return (
    <form className="form" onSubmit={submit} noValidate>
      <div className="field">
        <label htmlFor={`${uid}-transcript`}>Lecture text</label>
        <textarea
          id={`${uid}-transcript`}
          rows={8}
          value={transcript}
          disabled={busy}
          onChange={(e) => onTranscriptChange(e.target.value)}
          {...err("transcript")}
        />
        {message("transcript")}
        <div className="field-row">
          <span className="meta num">
            {transcript.length.toLocaleString("en-US")} of {maxChars.toLocaleString("en-US")} characters
          </span>
          {lectureSelected && <button type="button" className="btn btn--secondary" disabled={busy || savingTranscript || !transcript.trim()}
            onClick={onSaveTranscript}>{savingTranscript ? "Saving…" : "Save text"}</button>}
          <button type="button" className="btn btn--secondary" disabled={busy} onClick={() => fileInput.current?.click()}>
            <Glyph name="upload" />Upload text file
          </button>
          <input
            ref={fileInput}
            type="file"
            accept=".txt,text/plain"
            className="visually-hidden"
            tabIndex={-1}
            aria-label="Choose a text file"
            onChange={(e) => {
              void loadFile(e.target.files?.[0]);
              e.target.value = "";
            }}
          />
        </div>
        {transcriptMessage && <p className="meta" role="status">{transcriptMessage}</p>}
      </div>

      <div className="field-pair">
        <div className="field">
          <label htmlFor={`${uid}-grade`}>Grade</label>
          <select id={`${uid}-grade`} value={grade} disabled={busy} onChange={(e) => setGrade(Number(e.target.value))}>
            {GRADES.map((g) => <option key={g} value={g}>{g}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor={`${uid}-subject`}>Subject</label>
          <input
            id={`${uid}-subject`}
            type="text"
            value={subject}
            disabled={busy}
            placeholder="Science"
            onChange={(e) => setSubject(e.target.value)}
            {...err("subject")}
          />
          {message("subject")}
        </div>
        <div className="field">
          <label htmlFor={`${uid}-language`}>Language</label>
          <select id={`${uid}-language`} value={language} disabled={busy} onChange={(e) => changeLanguage(e.target.value as Language)}>
            {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
        </div>
      </div>

      <fieldset className="field choices" id={`${uid}-formats`} tabIndex={-1} disabled={busy}>
        <legend>What to create</legend>
        {FORMATS.map((f) => {
          const blocked = isBlocked(f.id);
          return (
            <label key={f.id} className="choice">
              <input
                type="checkbox"
                checked={selected.includes(f.id) && !blocked}
                disabled={blocked}
                onChange={(e) => toggle(f.id, e.target.checked)}
              />
              <span className={`swatch kind-${KIND[f.id]}`} aria-hidden="true" />
              <span className="choice-text">
                <span className="choice-name">{f.label}</span>
                {f.hint && <span className="meta">{f.hint}</span>}
              </span>
            </label>
          );
        })}
        {videoBlocked && <p className="meta">Videos are in English only for now.</p>}
        {!videoBlocked && narratorMissing && <p className="meta">Videos with a voice are not available right now.</p>}
        {message("formats")}
      </fieldset>

      {serverError && <p className="field-error" role="alert">{errorMessage(serverError)}</p>}

      <button type="submit" className="btn btn--primary" disabled={busy}>
        {busy ? "Working…" : <><Glyph name="plus" />Create material</>}
      </button>
    </form>
  );
}
