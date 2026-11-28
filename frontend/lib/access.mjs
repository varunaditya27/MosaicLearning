/**
 * Who may open which address. `proxy.ts` asks the backend who is signed in, then applies these rules before any page
 * is drawn or any request reaches the content engine. The same rules are written once, here, so they can be tested.
 */

const TEACHER_API = ["/api/v1/jobs", "/api/v1/lectures", "/api/v1/health"];
const TEACHER_PAGES = ["/studio", "/lectures", "/teacher"];

const under = (path, base) => path === base || path.startsWith(`${base}/`);
// The backend's own jobs (ids start with job_): answers and revisions. The backend checks who owns each one.
const BACKEND_JOB = /^\/api\/v1\/jobs\/job_[A-Za-z0-9]+(\/|$)/;

/**
 * @param {string} pathname
 * @param {{ role: "teacher" | "student" } | null} user  the signed-in person, or null
 * @returns {{ action: "allow" } | { action: "redirect", to: string } | { action: "deny", status: 401 | 403, code: string }}
 */
export function decideAccess(pathname, user) {
  if (BACKEND_JOB.test(pathname)) return { action: "allow" };
  if (TEACHER_API.some((base) => under(pathname, base))) {
    if (!user) return { action: "deny", status: 401, code: "unauthenticated" };
    return user.role === "teacher" ? { action: "allow" } : { action: "deny", status: 403, code: "forbidden" };
  }
  const wants = TEACHER_PAGES.some((base) => under(pathname, base)) ? "teacher" : under(pathname, "/student") ? "student" : null;
  if (!wants) return { action: "allow" };
  if (!user) return { action: "redirect", to: `/login?next=${encodeURIComponent(pathname)}` };
  if (user.role === wants) return { action: "allow" };
  return { action: "redirect", to: user.role === "teacher" ? "/teacher" : "/student" };
}
