import type { ApiError, Criterion, Format, Language, Problem } from "./api/engine";

export const FORMATS: { id: Format; label: string; hint: string; video: boolean }[] = [
  { id: "notes", label: "Notes", hint: "Key terms and facts to revise", video: false },
  { id: "quiz", label: "Quiz", hint: "Questions with the reason for each answer", video: false },
  { id: "slides", label: "Slides", hint: "A deck to study from", video: false },
  { id: "explanation", label: "Explanation", hint: "Why and how, with an example", video: false },
  { id: "animation", label: "Video, no voice", hint: "Pictures and words only", video: true },
  { id: "narrated_video", label: "Video with voice", hint: "A narrator explains it", video: true },
];

export type Kind = "read" | "practice" | "present" | "watch";

/** One colour per kind of material: reading, practice, presenting, watching. */
export const KIND: Record<Format, Kind> = {
  notes: "read", explanation: "read", quiz: "practice", slides: "present", animation: "watch", narrated_video: "watch",
};

export const LABEL: Record<Format, string> = Object.fromEntries(FORMATS.map((f) => [f.id, f.label])) as Record<Format, string>;

export const LANGUAGES: { id: Language; label: string }[] = [
  { id: "en", label: "English" },
  { id: "hi", label: "Hindi" },
  { id: "kn", label: "Kannada" },
  { id: "te", label: "Telugu" },
  { id: "ta", label: "Tamil" },
];

export const CRITERIA: Record<Criterion, string> = {
  curriculum_alignment: "Fits the grade and subject",
  factual_accuracy: "Facts are correct",
  completeness: "Covers the lesson",
  age_appropriateness: "Right for the age",
  clarity: "Easy to follow",
  language_quality: "Writing quality",
};

export interface Step { stages: string[]; label: string }

export function stepsFor(formats: Format[]): Step[] {
  const steps: Step[] = [{ stages: ["queued", "starting", "condensing", "writing", "typesetting"], label: "Writing and checking your material" }];
  if (formats.some((f) => f === "animation" || f === "narrated_video")) {
    steps.push(
      { stages: ["narrating", "planning_timing"], label: "Planning the video" },
      { stages: ["rendering"], label: "Drawing the scenes" },
      { stages: ["assembling"], label: "Putting the video together" },
    );
  }
  return steps;
}

/** What to tell the person when a field of a form was refused, in words about their task rather than the field's name. */
const FIELD_HELP: Record<string, string> = {
  "/email": "Enter a valid email address.",
  "/password": "Use a password with at least 8 characters.",
  "/display_name": "Enter your name.",
  "/name": "Enter a class name, up to 80 characters.",
  "/subject": "Enter a subject, such as science.",
  "/grade": "Choose a grade from 1 to 12.",
  "/code": "A class code is 6 letters and numbers.",
  "/feedback": "Write what should change, in up to 2,000 characters.",
  "/transcript_text": "Add the lecture text first.",
  "/formats": "Choose at least one thing to create.",
  "/class_ids": "Choose at least one class.",
};

function fieldHelp(p: Problem): string {
  const lines = (p.errors ?? []).map((e) => FIELD_HELP[e.field] ?? "Check the details and try again.");
  return lines.length ? [...new Set(lines)].join(" ") : "Check the details and try again.";
}

/** The refused fields of a form, each with its own message, keyed by field name (for showing it under that field). */
export function fieldMessages(error: ApiError | Problem): Record<string, string> {
  const p = "problem" in error ? error.problem : error;
  return Object.fromEntries((p.errors ?? []).map((e) => [e.field.replace(/^\//, ""), FIELD_HELP[e.field] ?? "Check this and try again."]));
}

/** Messages for the studio. */
export function errorMessage(error: ApiError | Problem): string {
  const p = "problem" in error ? error.problem : error;
  switch (p.code) {
    case "validation_failed": return fieldHelp(p);
    case "payload_too_large": return "The lecture text is too long. Shorten it and try again.";
    case "rate_limited": return `A lot of people are using this right now. Please try again in ${p.retry_after_seconds ?? 60} seconds.`;
    case "upstream_unavailable": return "The AI that writes and answers is busy or unreachable right now. Try again in a minute.";
    case "generation_failed": return "We could not finish making this. Please try again.";
    case "job_cancelled": return "Cancelled. Nothing was kept.";
    case "not_found": return "These results are no longer saved. Results are kept for 24 hours.";
    case "network": return "We could not connect. Check your internet connection and try again.";
    default: return "Something went wrong. Please try again.";
  }
}

/** Messages for the account, class and review screens. Screens that know more pass their own for a code. */
export function portalMessage(error: ApiError | Problem, own: Partial<Record<string, string>> = {}): string {
  const p = "problem" in error ? error.problem : error;
  if (own[p.code]) return own[p.code]!;
  switch (p.code) {
    case "validation_failed": return fieldHelp(p);
    case "unauthenticated": return "Please sign in to continue.";
    case "forbidden": return "Your account does not have access to this.";
    case "not_found": return "We could not find that. It may have been removed.";
    case "conflict": return "Someone already changed this. Reload the page to see the latest.";
    case "upstream_unavailable": return "The AI that writes and answers is busy or unreachable right now. Try again in a minute.";
    case "network": return "We could not connect. Check your internet connection and try again.";
    default: return "Something went wrong. Please try again.";
  }
}

/** A subject as the person would write it: "social-science" becomes "Social science". */
export function subjectLabel(slug: string): string {
  const words = slug.replace(/-/g, " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

export function slugify(text: string): string {
  return text
    .normalize("NFKD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 120)
    .replace(/-+$/g, "");
}

export function formatClock(totalSeconds: number): string {
  const s = Math.max(0, Math.floor(totalSeconds));
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
}
