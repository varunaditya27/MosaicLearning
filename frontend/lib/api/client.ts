import createClient from "openapi-fetch";
import { ApiError, type Problem } from "./engine";
import { signInAgainOn401 } from "./renew";
import type { components, paths } from "./generated/backend";

export type Schemas = components["schemas"];

/** The backend's CSRF guard. The contract makes it a required header on every state-changing call, so the types force `params: { header: CSRF }`. */
export const CSRF = { "X-Requested-With": "mosaic" } as const;

/** A 401 outside the sign-in calls means the session ended (see renew.ts). */
async function sessionFetch(request: Request): Promise<Response> {
  const path = new URL(request.url).pathname;
  const response = await fetch(request);
  return path.startsWith("/api/v1/auth/") || path === "/api/v1/users/me" ? response : signInAgainOn401(response);
}

/** The typed client for the backend. Cookies carry the session; no token is ever visible to JavaScript. */
export const backend = createClient<paths>({ baseUrl: "", fetch: sessionFetch });

const network: Problem = { title: "Network error", status: 0, code: "network", retryable: true };
const isProblem = (e: unknown): e is Problem => typeof e === "object" && e !== null && "code" in e;

/** Awaits a client call and returns its data, or throws an ApiError built from the problem document. */
export async function call<T>(request: Promise<{ data?: T; error?: unknown; response: Response }>): Promise<T> {
  let result;
  try {
    result = await request;
  } catch {
    throw new ApiError(network);
  }
  if (result.response.ok) return result.data as T;
  if (isProblem(result.error)) throw new ApiError(result.error);
  // A 5xx without a problem document came from the proxy: it could not reach the backend.
  throw new ApiError(result.response.status >= 500 ? network : { ...network, code: "internal_error", retryable: false });
}
