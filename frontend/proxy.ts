import { NextResponse, type NextRequest } from "next/server";
import { decideAccess, forEngine } from "./lib/access.mjs";

// Read when the server starts, so the Docker image can point at the backend with an environment variable.
const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8010";

/** Who is signed in, as the backend sees it. The session cookie is httpOnly, so only the server can pass it on. */
async function whoIsSignedIn(request: NextRequest): Promise<{ id: string; role: "teacher" | "student" } | null> {
  const cookie = request.headers.get("cookie");
  if (!cookie) return null;
  try {
    const response = await fetch(`${backend}/api/v1/users/me`, { headers: { cookie }, cache: "no-store" });
    return response.ok ? await response.json() : null;
  } catch {
    return null; // an unreachable backend is treated as "not signed in", never as "allowed"
  }
}

/** The door of the studio: only a signed-in teacher gets past it, for its pages and for the requests behind them. */
export async function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const user = await whoIsSignedIn(request);
  const decision = decideAccess(pathname, user, search);
  if (decision.action === "redirect") return NextResponse.redirect(new URL(decision.to, request.url));
  if (decision.action === "deny") {
    const title = decision.status === 401 ? "Unauthenticated" : "Forbidden";
    return NextResponse.json(
      { type: "about:blank", title, status: decision.status, code: decision.code, retryable: false },
      { status: decision.status, headers: { "content-type": "application/problem+json" } },
    );
  }
  // The content engine has no sign-in. It trusts this header to say whose jobs and lectures to show, so anything the
  // browser sent under that name is dropped first.
  const headers = new Headers(request.headers);
  headers.delete("x-mosaic-teacher");
  if (user && forEngine(pathname)) headers.set("x-mosaic-teacher", user.id);
  return NextResponse.next({ request: { headers } });
}

export const config = {
  matcher: ["/login", "/register", "/studio", "/lectures", "/teacher/:path*", "/student/:path*", "/api/v1/jobs/:path*", "/api/v1/lectures/:path*", "/api/v1/health", "/api/v1/render/:path*"],
};
