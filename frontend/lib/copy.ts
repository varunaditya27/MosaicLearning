import type { ApiError, Criterion, Format, Language, Problem } from "./api/engine";

export const FORMATS: { id: Format; label: string; hint: string; video: boolean }[] = [
  { id: "notes", label: "Notes", hint: "", video: false },
  { id: "quiz", label: "Quiz", hint: "", video: false },
  { id: "slides", label: "Slides", hint: "", video: false },
  { id: "explanation", label: "Explanation", hint: "Plain-language summary", video: false },
  { id: "animation", label: "Silent animation", hint: "No voice-over", video: true },
  { id: "narrated_video", label: "Narrated video", hint: "With a voice-over", video: true },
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
  curriculum_alignment: "Fit to grade and subject",
  factual_accuracy: "Factual accuracy",
  completeness: "Completeness",
  age_appropriateness: "Age appropriateness",
  clarity: "Clarity",
  language_quality: "Language quality",
};

export interface Step { stages: string[]; label: string }

export function stepsFor(formats: Format[]): Step[] {
  const steps: Step[] = [{ stages: ["queued", "starting", "condensing", "writing", "typesetting"], label: "Writing and checking the text" }];
  if (formats.some((f) => f === "animation" || f === "narrated_video")) {
    steps.push(
      { stages: ["narrating", "planning_timing"], label: "Timing the scenes" },
      { stages: ["rendering"], label: "Rendering the scenes" },
      { stages: ["assembling"], label: "Joining the video" },
    );
  }
  return steps;
}

export function errorMessage(error: ApiError | Problem): string {
  const p = "problem" in error ? error.problem : error;
  switch (p.code) {
    case "validation_failed":
      return p.errors?.length
        ? p.errors.map((e) => e.message).join(" ")
        : "The service did not accept that request.";
    case "payload_too_large": return "The transcript is too long. Shorten it and try again.";
    case "rate_limited": return `Too many jobs right now. Try again in ${p.retry_after_seconds ?? 60} seconds.`;
    case "upstream_unavailable": return "The AI service is not available. Check its settings and try again.";
    case "generation_failed": return "This could not be completed.";
    case "job_cancelled": return "Cancelled. Nothing was kept.";
    case "not_found": return "These results no longer exist. They are kept for 24 hours.";
    case "network": return "Could not reach the service. Check that it is running.";
    default: return "Something went wrong.";
  }
}

/** Messages for the account, class and review screens. Screens that know more pass their own for a code. */
export function portalMessage(error: ApiError | Problem, own: Partial<Record<string, string>> = {}): string {
  const p = "problem" in error ? error.problem : error;
  if (own[p.code]) return own[p.code]!;
  switch (p.code) {
    case "validation_failed": return p.errors?.length ? p.errors.map((e) => e.message).join(" ") : "Check the details and try again.";
    case "unauthenticated": return "Sign in to continue.";
    case "forbidden": return "You cannot do that with this account.";
    case "not_found": return "That could not be found. It may have been removed.";
    case "conflict": return "That has already been done.";
    case "network": return "Could not reach the service. Check that it is running.";
    default: return "Something went wrong.";
  }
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
