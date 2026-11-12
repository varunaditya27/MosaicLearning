import type { Criterion, Format, Language } from "./api";

export const LANGUAGES: { id: Language; label: string }[] = [
  { id: "en", label: "English" },
  { id: "hi", label: "Hindi" },
  { id: "kn", label: "Kannada" },
  { id: "te", label: "Telugu" },
  { id: "ta", label: "Tamil" },
];
export const LANGUAGE_LABEL = Object.fromEntries(LANGUAGES.map((l) => [l.id, l.label])) as Record<Language, string>;

export const FORMATS: { id: Format; label: string; hint: string; video: boolean }[] = [
  { id: "notes", label: "Notes", hint: "Structured study notes", video: false },
  { id: "explanation", label: "Explanation", hint: "Plain-language summary", video: false },
  { id: "quiz", label: "Quiz", hint: "Five checked questions", video: false },
  { id: "slides", label: "Slides", hint: "Deck with a PDF export", video: false },
  { id: "animation", label: "Animation", hint: "Silent, English only", video: true },
  { id: "narrated_video", label: "Narrated video", hint: "Voice-over, English only", video: true },
];
export const FORMAT_LABEL = Object.fromEntries(FORMATS.map((f) => [f.id, f.label])) as Record<Format, string>;

export const CRITERIA: Record<Criterion, string> = {
  curriculum_alignment: "Fit to grade and subject",
  factual_accuracy: "Factual accuracy",
  completeness: "Completeness",
  age_appropriateness: "Age appropriateness",
  clarity: "Clarity",
  language_quality: "Language quality",
};

/** content-engine job stages, in a readable form. */
export const ENGINE_STAGE: Record<string, string> = {
  queued: "Queued",
  starting: "Starting",
  condensing: "Condensing the transcript",
  writing: "Writing and reviewing drafts",
  typesetting: "Typesetting slides",
  narrating: "Recording narration",
  planning_timing: "Timing the scenes",
  rendering: "Rendering video",
  assembling: "Assembling video",
  done: "Done",
};

export function duration(seconds: number | null | undefined): string {
  if (seconds == null) return "—";
  const s = Math.round(seconds);
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const r = s % 60;
  return h ? `${h}h ${m}m` : m ? `${m}m ${r.toString().padStart(2, "0")}s` : `${r}s`;
}

export function timestamp(ms: number): string {
  const s = Math.floor(ms / 1000);
  return `${Math.floor(s / 60)}:${(s % 60).toString().padStart(2, "0")}`;
}

export function relativeTime(iso: string): string {
  const diff = (Date.now() - new Date(iso).getTime()) / 1000;
  if (diff < 60) return "just now";
  if (diff < 3600) return `${Math.floor(diff / 60)} min ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} h ago`;
  return new Date(iso).toLocaleDateString();
}

export function percent(value: number | null | undefined): string {
  return value == null ? "—" : `${Math.round(value * 100)}%`;
}
