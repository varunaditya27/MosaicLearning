/**
 * Who may open which address. `proxy.ts` asks the backend who is signed in, then applies these rules before any page
 * is drawn or any request reaches the content engine. The same rules are written once, here, so they can be tested.
 */

const TEACHER_API = ["/api/v1/jobs", "/api/v1/lectures", "/api/v1/health"];
const TEACHER_PAGES = ["/studio", "/lectures", "/teacher"];

const under = (path, base) => path === base || path.startsWith(`${base}/`);
const SIGN_IN_PAGES = ["/login", "/register"];

/** A `next` address that stays on this site: a path, never `//other.site`, `/\\other.site` (browsers read both as
 * another site) or a full URL. */
export const safeNext = (next) => (next && next.startsWith("/") && !/^\/[\\/]/.test(next) ? next : null);
// The backend's own jobs (ids start with job_): answers and revisions. The backend checks who owns each one.
const BACKEND_JOB = /^\/api\/v1\/jobs\/job_[A-Za-z0-9]+(\/|$)/;
// The content engine's drawing route is for the backend alone: no browser needs it, so nobody gets through.
const BACKEND_ONLY = "/api/v1/render";

/** Whether this address is answered by the content engine, which must be told which teacher is asking. */
export const forEngine = (pathname) => TEACHER_API.some((base) => under(pathname, base)) && !BACKEND_JOB.test(pathname);

/**
 * @param {string} pathname
 * @param {{ role: "teacher" | "student" } | null} user  the signed-in person, or null
 * @param {string} [search]  the query string with its "?", kept in the address to come back to
 * @returns {{ action: "allow" } | { action: "redirect", to: string } | { action: "deny", status: 401 | 403, code: string }}
 */
export function decideAccess(pathname, user, search = "") {
  // Someone already signed in does not see the sign-in form: they go where they were going, or home.
  if (SIGN_IN_PAGES.includes(pathname)) {
    if (!user) return { action: "allow" };
    const next = safeNext(new URLSearchParams(search).get("next"));
    return { action: "redirect", to: next ?? (user.role === "teacher" ? "/teacher" : "/student") };
  }
  if (under(pathname, BACKEND_ONLY)) return { action: "deny", status: 403, code: "forbidden" };
  if (BACKEND_JOB.test(pathname)) return { action: "allow" };
  if (TEACHER_API.some((base) => under(pathname, base))) {
    if (!user) return { action: "deny", status: 401, code: "unauthenticated" };
    return user.role === "teacher" ? { action: "allow" } : { action: "deny", status: 403, code: "forbidden" };
  }
  const wants = TEACHER_PAGES.some((base) => under(pathname, base)) ? "teacher" : under(pathname, "/student") ? "student" : null;
  if (!wants) return { action: "allow" };
  if (!user) return { action: "redirect", to: `/login?next=${encodeURIComponent(pathname + search)}` };
  if (user.role === wants) return { action: "allow" };
  return { action: "redirect", to: user.role === "teacher" ? "/teacher" : "/student" };
}
