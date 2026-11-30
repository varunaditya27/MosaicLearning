"use client";

import { Glyph, GlyphTile } from "@/components/brand/Glyph";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError, getTranscriptionHealth, type Language } from "@/lib/api/engine";
import { deleteLecture, getLecture, getLectureTranscript, listLectures, uploadLecture, type Lecture, type LectureTranscript } from "@/lib/api/lectures";
import { LANGUAGES } from "@/lib/copy";
import { TranscriptConfidence } from "./TranscriptConfidence";

const QUALITY = { good: "clear", fair: "fair", poor: "poor" } as const;

interface Props {
  disabled: boolean;
  canChange: () => boolean;
  onSelect: (lecture: Lecture | null) => void;
  onUpdate: (lecture: Lecture) => void;
  onReady: (lecture: Lecture, transcript: LectureTranscript) => void;
  onViewJob: (jobId: string) => void;
  refreshKey: number;
  onUploadingChange: (uploading: boolean) => void;
  onLoadingChange: (loading: boolean) => void;
  currentJobId: string | null;
}

function message(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.code === "unsupported_media_type") return "Choose an mp3, m4a, wav, ogg, flac, or webm file.";
    if (error.code === "payload_too_large") return "The audio file must be under 200 MB.";
    return error.problem.detail || "Could not complete this request. Try again.";
  }
  return "Could not reach the service. Check that it is running.";
}

export function LectureAudio({ disabled, canChange, onSelect, onUpdate, onReady, onViewJob, refreshKey, onUploadingChange, onLoadingChange, currentJobId }: Props) {
  const [items, setItems] = useState<Lecture[]>([]);
  // From the router, not window.location: on an in-app link the address bar may not show the new URL yet.
  const params = useSearchParams();
  const [selected, setSelected] = useState(() => params.get("lecture") ?? "");
  const [lecture, setLecture] = useState<Lecture | null>(null);
  // One Idempotency-Key per file: retrying the same file does not make a second lecture; another file gets a new key.
  const uploadKey = useRef<{ file: string; key: string } | null>(null);
  const [original, setOriginal] = useState<LectureTranscript["original"]>(null);
  const [language, setLanguage] = useState<Language>("en");
  const [title, setTitle] = useState("");
  const [engine, setEngine] = useState("");
  const [detectSpeakers, setDetectSpeakers] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);
  const [connected, setConnected] = useState<boolean | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const noisySegments = new Map(original?.metadata.noisy_segments?.map((item) => [item.segment_id, item.severity]) ?? []);

  const refresh = useCallback(async () => {
    try { setItems((await listLectures()).items); }
    catch (e) { setError(message(e)); }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    listLectures(controller.signal).then((result) => setItems(result.items), (e) => {
      if (!controller.signal.aborted) setError(message(e));
    });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    const check = () => getTranscriptionHealth(controller.signal).then(
      (health) => setConnected(health.available),
      () => { if (!controller.signal.aborted) setConnected(false); },
    );
    void check();
    const timer = setInterval(check, 30000);
    return () => { controller.abort(); clearInterval(timer); };
  }, []);

  useEffect(() => {
    if (!selected) return;
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    const poll = async () => {
      try {
        const current = await getLecture(selected, controller.signal);
        if (controller.signal.aborted) return;
        setLecture(current);
        onUpdate(current);
        if (current.status === "transcribing") {
          timer = setTimeout(poll, 1500);
        } else if (current.status === "transcribed") {
          onLoadingChange(true);
          const transcript = await getLectureTranscript(selected, controller.signal);
          if (controller.signal.aborted) return;
          setOriginal(transcript.original);
          onReady(current, transcript);
          void refresh();
        } else {
          onLoadingChange(false);
          void refresh();
        }
      } catch (e) {
        if (!controller.signal.aborted) { setError(message(e)); onLoadingChange(false); }
      }
    };
    void poll();
    return () => { controller.abort(); if (timer) clearTimeout(timer); };
  }, [selected, onUpdate, onReady, onLoadingChange, refresh, refreshKey]);

  function select(id: string) {
    const next = items.find((item) => item.id === id) ?? null;
    if (!canChange()) return;
    onSelect(next);
    setError(null);
    setConfirmDelete(false);
    setCopied(false);
    setOriginal(null);
    setLecture(next);
    setSelected(id);
  }

  function keyFor(file: File) {
    const id = `${file.name}:${file.size}:${file.lastModified}`;
    if (uploadKey.current?.file !== id) uploadKey.current = { file: id, key: crypto.randomUUID() };
    return uploadKey.current.key;
  }

  async function upload(file: File) {
    if (file.size > 200 * 1024 * 1024) { setError("The audio file must be under 200 MB."); return; }
    setUploading(true);
    onUploadingChange(true);
    setError(null);
    try {
      const created = await uploadLecture(file, language, detectSpeakers, title.trim(), engine, keyFor(file));
      setItems((current) => [created, ...current]);
      setLecture(created);
      setOriginal(null);
      setCopied(false);
      onSelect(created);
      setSelected(created.id);
      setTitle("");
      uploadKey.current = null;
    } catch (e) { setError(message(e)); }
    finally { setUploading(false); onUploadingChange(false); }
  }

  async function remove() {
    if (!lecture) return;
    setDeleting(true);
    try {
      await deleteLecture(lecture.id);
      setItems((current) => current.filter((item) => item.id !== lecture.id));
      setSelected("");
      setLecture(null);
      setOriginal(null);
      setConfirmDelete(false);
      onSelect(null);
    } catch (e) { setError(message(e)); }
    finally { setDeleting(false); }
  }

  return (
    <section className="lecture-input" aria-labelledby="audio-title">
      <div className="lecture-input__heading">
        <GlyphTile name="mic" kind="present" small />
        <div><h2 id="audio-title">Start with a lecture</h2><p className="meta">Or paste the lecture text below.</p></div>
      </div>
      {connected !== null && <p className="meta" role="status">{connected ? "Turning audio into text is ready." : "Turning audio into text is not available right now. You can still paste the lecture text."}</p>}
      <div className="field">
        <label htmlFor="lecture-choice">Saved lectures</label>
        <select id="lecture-choice" value={selected} disabled={disabled || uploading} onChange={(e) => select(e.target.value)}>
          <option value="">No lecture selected</option>
          {items.map((item) => <option key={item.id} value={item.id}>{item.title}</option>)}
        </select>
      </div>
      <div className="lecture-input__upload">
        <div className="field"><label htmlFor="audio-language">Spoken language</label>
          <select id="audio-language" value={language} disabled={disabled || uploading}
            onChange={(e) => setLanguage(e.target.value as Language)}>
            {LANGUAGES.map((item) => <option key={item.id} value={item.id}>{item.label}</option>)}
          </select>
        </div>
        <button type="button" className="btn btn--secondary" disabled={disabled || uploading}
          onClick={() => { if (canChange()) fileInput.current?.click(); }}>
          {uploading ? "Uploading…" : <><Glyph name="upload" />Upload audio</>}
        </button>
        <input ref={fileInput} type="file" accept=".mp3,.m4a,.wav,.ogg,.flac,.webm,audio/*" className="visually-hidden"
          tabIndex={-1} aria-label="Upload lecture audio" onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (file) void upload(file);
          }} />
      </div>
      <div className="field"><label htmlFor="recording-title">Lecture title <span className="meta">(optional)</span></label>
        <input id="recording-title" type="text" maxLength={120} value={title} disabled={disabled || uploading}
          placeholder="Use the file name" onChange={(e) => setTitle(e.target.value)} />
      </div>
      <label className="lecture-input__speakers"><input type="checkbox" checked={detectSpeakers} disabled={disabled || uploading}
        onChange={(e) => setDetectSpeakers(e.target.checked)} /> Tell speakers apart <span className="meta">(needs extra setup; can be wrong)</span></label>
      {language !== "en" && <details><summary>More options</summary>
        <div className="field"><label htmlFor="audio-engine">Speech tool</label>
          <select id="audio-engine" value={engine} disabled={disabled || uploading} onChange={(e) => setEngine(e.target.value)}>
            <option value="">Default</option>
            <option value="indic-conformer">Indian-language tool</option>
          </select>
        </div>
      </details>}
      <p className="meta">Lectures can be up to 90 minutes and 200 MB. Your lecture and its text stay on this computer until you delete them. When you press Create, the text is sent to the AI service that writes your material.</p>
      {lecture && <div className="lecture-input__status" aria-live="polite">
        <div className="field-row"><strong>{lecture.title}</strong><span className="meta">{lecture.status === "transcribing" ? "Turning it into text" : lecture.status === "transcribed" ? "Ready to read" : "Could not be turned into text"}</span></div>
        {lecture.status === "transcribing" && <><progress max={100} value={lecture.progress ?? 0} aria-label="Transcription progress" />
          <p className="meta">{lecture.progress ?? 0}% done</p></>}
        {lecture.status === "failed" && <p className="field-error">The audio could not be turned into text. You can paste the lecture text below instead.</p>}
        {lecture.status === "transcribed" && <p className="meta">Sound quality: {lecture.quality_flag ? QUALITY[lecture.quality_flag] : "unknown"}{lecture.overall_confidence != null && `, ${Math.round(lecture.overall_confidence * 100)}% sure of the words`}{lecture.speakers_detected != null && `, ${lecture.speakers_detected} ${lecture.speakers_detected === 1 ? "speaker" : "speakers"} heard`}</p>}
        {lecture.results_save_failed && <p className="field-error">We could not save these results with the lecture. Save or print what you need before you leave.</p>}
        {original && <TranscriptConfidence segments={original.transcription.segments} />}
        {original?.transcription.segments.length ? <details className="lecture-input__segments">
          <summary>Original text, with times</summary>
          <p className="meta">Who is speaking is a guess and may be wrong. Your edits below do not change this original.</p>
          <ol>{original.transcription.segments.map((segment) => <li key={segment.id}>
            <span className="meta num">{Math.floor(segment.start_time_ms / 60000)}:{String(Math.floor(segment.start_time_ms / 1000) % 60).padStart(2, "0")}{segment.speaker ? ` · ${segment.speaker}` : ""}</span>
            <span>{segment.text}{noisySegments.has(segment.id) && <span className="meta"> (background noise)</span>}</span>
          </li>)}</ol>
        </details> : null}
        <div className="actions">
          {(currentJobId || lecture.generation_job_id) && <button type="button" className="btn btn--secondary" disabled={disabled}
            onClick={() => onViewJob((currentJobId || lecture.generation_job_id)!)}>View last results</button>}
          <button type="button" className="btn btn--secondary" onClick={() => {
            if (!navigator.clipboard) { setError("We could not copy the link."); return; }
            void navigator.clipboard.writeText(window.location.href).then(() => setCopied(true), () => setError("We could not copy the link."));
          }}>{copied ? <><Glyph name="check" />Link copied</> : <><Glyph name="copy" />Copy link</>}</button>
          {confirmDelete ? <><span className="meta">Delete the lecture, its text and its saved results?</span>
            <button type="button" className="btn btn--secondary" disabled={disabled || deleting} onClick={() => void remove()}>Delete</button>
            <button type="button" className="btn btn--secondary" disabled={deleting} onClick={() => setConfirmDelete(false)}>Keep it</button></>
            : <button type="button" className="btn btn--secondary" disabled={disabled} onClick={() => setConfirmDelete(true)}><Glyph name="trash" />Delete lecture</button>}
        </div>
      </div>}
      {error && <p className="field-error" role="alert">{error}</p>}
    </section>
  );
}
