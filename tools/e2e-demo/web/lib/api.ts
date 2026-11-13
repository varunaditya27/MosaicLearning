// Types and calls for the DEMO bridge (/api/demo/*). These are NOT contract types: the real app will
// generate its client from contracts/openapi/backend.yaml. Material shapes mirror content-engine's
// output (same as frontend/lib/api.ts).

export type Language = "en" | "hi" | "kn" | "te" | "ta";
export type Format = "explanation" | "notes" | "quiz" | "slides" | "animation" | "narrated_video";
export type Criterion =
  | "curriculum_alignment" | "factual_accuracy" | "completeness"
  | "age_appropriateness" | "clarity" | "language_quality";
export type LectureStatus = "transcribing" | "transcribed" | "generating" | "ready" | "failed";
export type GenerationStatus = "queued" | "running" | "completed" | "failed" | "cancelled";
export type Speaker = "teacher" | "student" | "background";

export interface Problem {
  title: string;
  status: number;
  code: string;
  retryable: boolean;
  detail?: string;
  retry_after_seconds?: number;
  errors?: { field: string; message: string }[];
}

export interface Generation {
  job_id: string | null;
  status: GenerationStatus;
  stage: string | null;
  formats: Format[];
  grade: number;
  subject: string;
  output_language: Language;
  error: Problem | null;
  started_at: string;
  finished_at: string | null;
}

export interface Lecture {
  id: string;
  title: string;
  status: LectureStatus;
  transcription_status: string;
  progress: number;
  message: string | null;
  model: "english" | "indic";
  language: Language;
  engine: string | null;
  duration_seconds: number | null;
  quality_flag: "good" | "fair" | "poor" | null;
  overall_confidence: number | null;
  transcript_edited: boolean;
  error: Problem | null;
  generation: Generation | null;
  created_at: string;
}

export interface Segment {
  id: number;
  text: string;
  start_time_ms: number;
  end_time_ms: number;
  speaker?: Speaker;
  confidence: number;
}

export interface TranscriptionResult {
  job_id: string;
  lecture_id: string;
  transcription: { full_text: string; segments: Segment[] };
  metadata: {
    duration_seconds: number;
    model_used: string;
    engine?: string;
    language: Language;
    speakers_detected?: number;
    overall_confidence: number;
    quality_flag: "good" | "fair" | "poor";
    noisy_segments?: { segment_id: number; severity: "low" | "medium" | "high" }[];
  };
}

export interface Transcript {
  original: TranscriptionResult | null;
  edited_text: string | null;
  effective_text: string;
  edited_at: string | null;
}

export interface Review {
  passed: boolean;
  attempts: number;
  scores: Record<Criterion, number>;
  issues: { criterion: Criterion; message: string }[];
}

export interface TextBody { title: string; sections: { heading: string; body_md: string }[] }
export type QuizQuestion =
  | { type: "mcq"; prompt: string; options: string[]; answer_index: number; explanation: string }
  | { type: "true_false"; prompt: string; answer: boolean; explanation: string }
  | { type: "short_answer"; prompt: string; answer: string; explanation: string };
export interface QuizBody { questions: QuizQuestion[] }
export interface Slide {
  title: string;
  bullets: string[];
  explanation?: string;
  example?: string;
  question?: string;
  answer?: string;
}
export interface SlidesBody { deck_title: string; slides: Slide[]; pdf_url?: string }
export interface VideoBody {
  title: string;
  scenes: { heading: string; narration: string }[];
  duration_seconds: number;
  video_url: string;
  poster_url: string;
}

interface MaterialBase { output_language: Language; grounded: boolean; review: Review }
export type Material =
  | (MaterialBase & { format: "explanation" | "notes"; body: TextBody })
  | (MaterialBase & { format: "quiz"; body: QuizBody })
  | (MaterialBase & { format: "slides"; body: SlidesBody })
  | (MaterialBase & { format: "animation" | "narrated_video"; body: VideoBody });

export interface Materials { generation: Generation; materials: Material[] | null }

export interface Health { transcription_service: boolean; content_engine: boolean }

export interface GenerateRequest {
  grade: number;
  subject: string;
  output_language: Language;
  formats: Format[];
}

export class ApiError extends Error {
  constructor(public problem: Problem) {
    super(problem.code);
  }
  get code() {
    return this.problem.code;
  }
}

const networkProblem: Problem = { title: "Network error", status: 0, code: "network", retryable: true };

async function request<T>(path: string, init?: RequestInit & { json?: unknown }): Promise<T> {
  let res: Response;
  try {
    res = await fetch(path, {
      ...init,
      body: init?.json === undefined ? init?.body : JSON.stringify(init.json),
      headers: init?.json === undefined ? init?.headers : { "content-type": "application/json" },
      cache: "no-store",
    });
  } catch (e) {
    if (e instanceof DOMException && e.name === "AbortError") throw e;
    throw new ApiError(networkProblem);
  }
  if (res.status === 204) return undefined as T;
  if (!res.ok) {
    const isProblem = res.headers.get("content-type")?.includes("application/problem+json");
    const body = isProblem ? ((await res.json().catch(() => null)) as Problem | null) : null;
    if (!body && res.status >= 500) throw new ApiError(networkProblem);
    throw new ApiError(body ?? { title: "Request failed", status: res.status, code: "internal_error", retryable: false });
  }
  return (await res.json()) as T;
}

const lec = (id: string) => `/api/demo/lectures/${encodeURIComponent(id)}`;

export const api = {
  health: (signal?: AbortSignal) => request<Health>("/api/demo/health", { signal }),
  listLectures: (signal?: AbortSignal) => request<{ items: Lecture[] }>("/api/demo/lectures", { signal }),
  getLecture: (id: string, signal?: AbortSignal) => request<Lecture>(lec(id), { signal }),
  createLecture: (form: FormData) => request<Lecture>("/api/demo/lectures", { method: "POST", body: form }),
  deleteLecture: (id: string) => request<void>(lec(id), { method: "DELETE" }),
  getTranscript: (id: string, signal?: AbortSignal) => request<Transcript>(`${lec(id)}/transcript`, { signal }),
  putTranscript: (id: string, text: string) =>
    request<Transcript>(`${lec(id)}/transcript`, { method: "PUT", json: { text } }),
  generate: (id: string, json: GenerateRequest) =>
    request<Lecture>(`${lec(id)}/generate`, { method: "POST", json }),
  getMaterials: (id: string, signal?: AbortSignal) => request<Materials>(`${lec(id)}/materials`, { signal }),
};

/** A message for an error, chosen by its `code` (never by title or detail text). */
export function errorMessage(error: unknown): string {
  return error instanceof ApiError ? problemMessage(error.problem) : "Something went wrong.";
}

export function problemMessage(p: Problem): string {
  switch (p.code) {
    case "validation_failed":
      return p.errors?.length ? p.errors.map((e) => e.message).join(" ") : (p.detail ?? "The request was not accepted.");
    case "network":
      return "Cannot reach the demo bridge. Is it running on port 8090?";
    case "upstream_unavailable":
      // Prefer the service's own explanation (e.g. "The LLM provider kept failing; try again later.").
      return p.detail ?? "An upstream service is not reachable or still loading. Check that it is running.";
    case "payload_too_large":
      return p.detail ?? "That is too large.";
    case "unsupported_media_type":
      return "Upload mp3, m4a, wav, ogg, flac or webm audio.";
    case "rate_limited":
      return `Too many jobs right now. Try again in ${p.retry_after_seconds ?? 60} seconds.`;
    case "conflict":
      return p.detail ?? "That cannot be done right now.";
    case "not_found":
      return "Not found. The demo keeps lectures in memory, so a bridge restart clears them.";
    case "transcription_failed":
      return p.detail ?? "Transcription failed.";
    case "job_cancelled":
      return "The job was cancelled.";
    default:
      return p.detail ?? "Something went wrong.";
  }
}
