"use client";

import { useAsync } from "@/hooks/useAsync";
import { backend, call, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";

/** Used until the student saves their own: the backend answers 404 while nothing is set (contract). */
export const NO_CONTEXT: Schemas["LearningContext"] = { grade: 7, subject: "science", language: "en" };

/** The student's class and answer language from GET /context, or NO_CONTEXT when they have not set one. */
export function useLearningContext() {
  return useAsync(() => call(backend.GET("/api/v1/context", {})).catch((e) => {
    if (asApiError(e).code === "not_found") return NO_CONTEXT;
    throw e;
  }));
}
