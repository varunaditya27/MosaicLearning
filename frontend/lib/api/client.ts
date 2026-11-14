import createClient from "openapi-fetch";
import { ApiError, type Problem } from "./engine";
import { renewAndRetry } from "./renew";
import type { components, paths } from "./generated/backend";

export type Schemas = components["schemas"];

/** The backend's CSRF guard. The contract makes it a required header on every state-changing call, so the types force `params: { header: CSRF }`. */
export const CSRF = { "X-Requested-With": "mosaic" } as const;

/** A request that comes back 401 is retried once after the session is renewed (see renew.ts). */
async function renewingFetch(request: Request): Promise<Response> {
  const retry = request.clone();
  const path = new URL(request.url).pathname;
  const first = await fetch(request);
  return path.startsWith("/api/v1/auth/") ? first : renewAndRetry(first, () => fetch(retry));
}

/** The typed client for the backend. Cookies carry the session; no token is ever visible to JavaScript. */
export const backend = createClient<paths>({ baseUrl: "", fetch: renewingFetch });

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
