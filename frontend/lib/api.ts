export type Format = "explanation" | "notes" | "quiz" | "slides" | "animation" | "narrated_video";
export type Criterion =
  | "curriculum_alignment" | "factual_accuracy" | "completeness"
  | "age_appropriateness" | "clarity" | "language_quality";
export type Language = "en" | "hi" | "kn" | "te" | "ta";

export interface Problem {
  title: string;
  status: number;
  code: string;
  retryable: boolean;
  detail?: string;
  retry_after_seconds?: number;
  errors?: { field: string; message: string }[];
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
export interface Slide { title: string; bullets: string[]; explanation: string; example: string; question: string; answer: string }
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

export type JobStatus = "queued" | "running" | "completed" | "failed" | "cancelled";
export interface Job {
  job_id: string;
  status: JobStatus;
  stage: string;
  created_at: string;
  formats: Format[];
  result?: { materials: Material[] };
  error?: Problem;
}

export interface JobRequest {
  transcript_text: string;
  grade: number;
  subject: string;
  output_language: Language;
  formats: Format[];
}

export interface Health {
  llm_provider: string;
  ffmpeg: boolean;
  kokoro_files: boolean;
  max_transcript_chars: number;
}

export class ApiError extends Error {
  constructor(public problem: Problem) {
    super(problem.code);
  }
  get code() { return this.problem.code; }
}

const networkProblem: Problem = {
  title: "Network error", status: 0, code: "network", retryable: true,
};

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
    // The engine always answers with a problem document, so a 5xx without one came from the proxy: it could not reach the engine.
    if (!body && res.status >= 500) throw new ApiError(networkProblem);
    throw new ApiError(body ?? { title: "Request failed", status: res.status, code: "internal_error", retryable: false });
  }
  return (await res.json()) as T;
}

export const getHealth = (signal?: AbortSignal) => request<Health>("/api/v1/health", { signal });
export const createJob = (json: JobRequest) => request<Job>("/api/v1/jobs", { method: "POST", json });
export const getJob = (id: string, signal?: AbortSignal) =>
  request<Job>(`/api/v1/jobs/${encodeURIComponent(id)}`, { signal });
export const deleteJob = (id: string) =>
  request<void>(`/api/v1/jobs/${encodeURIComponent(id)}`, { method: "DELETE" });
