import { backend, call, CSRF, type Schemas } from "./client";
import type { Language } from "./engine";

/** A teacher's lectures, through the backend, which keeps each teacher's lectures their own (contracts/DECISIONS.md P29). */
export type Lecture = Schemas["Lecture"];
export type LectureTranscript = Schemas["LectureTranscript"];

const path = (id: string) => ({ path: { lecture_id: id } });

export const listLectures = async (signal?: AbortSignal) =>
  call(backend.GET("/api/v1/lectures", { params: { query: { limit: 100 } }, signal }));
export const getLecture = (id: string, signal?: AbortSignal) =>
  call(backend.GET("/api/v1/lectures/{lecture_id}", { params: path(id), signal }));
export const getLectureTranscript = (id: string, signal?: AbortSignal) =>
  call(backend.GET("/api/v1/lectures/{lecture_id}/transcript", { params: path(id), signal }));
export const saveLectureTranscript = (id: string, text: string) =>
  call(backend.PUT("/api/v1/lectures/{lecture_id}/transcript", { params: { ...path(id), header: CSRF }, body: { text } }));
export const deleteLecture = (id: string) =>
  call(backend.DELETE("/api/v1/lectures/{lecture_id}", { params: { ...path(id), header: CSRF } }));

/** `key` is one Idempotency-Key per choice of class, language and formats: pressing Generate again after a failure reuses it. */
export const processLecture = (id: string, body: Schemas["ProcessLectureRequest"], key: string) =>
  call(backend.POST("/api/v1/lectures/{lecture_id}/process", { params: { ...path(id), header: { ...CSRF, "Idempotency-Key": key } }, body }));

/** `key` is one Idempotency-Key per upload attempt: sending the same file again with it does not make a second lecture. */
export function uploadLecture(audio: File, language: Language, speakerDetection: boolean, title: string, engine: string, key: string) {
  const body = {
    audio: audio as unknown as string, model: language === "en" ? "english" as const : "indic" as const, language, title,
    speaker_detection: speakerDetection, ...(engine && language !== "en" ? { engine: engine as Schemas["UploadLectureRequest"]["engine"] } : {}),
  };
  return call(backend.POST("/api/v1/lectures/upload", {
    params: { header: { ...CSRF, "Idempotency-Key": key } }, body,
    // openapi-fetch sends JSON by default; the upload is multipart, built from the same fields.
    bodySerializer: (fields) => {
      const form = new FormData();
      for (const [k, v] of Object.entries(fields)) form.append(k, k === "audio" ? audio : String(v));
      return form;
    },
  }));
}
