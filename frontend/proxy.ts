import { NextResponse, type NextRequest } from "next/server";
import { decideAccess } from "./lib/access.mjs";

// Read when the server starts, so the Docker image can point at the backend with an environment variable.
const backend = process.env.BACKEND_URL ?? "http://127.0.0.1:8010";

/** Who is signed in, as the backend sees it. The session cookie is httpOnly, so only the server can pass it on. */
async function whoIsSignedIn(request: NextRequest): Promise<{ role: "teacher" | "student" } | null> {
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
  const decision = decideAccess(pathname, await whoIsSignedIn(request), search);
  if (decision.action === "redirect") return NextResponse.redirect(new URL(decision.to, request.url));
  if (decision.action === "deny") {
    const title = decision.status === 401 ? "Unauthenticated" : "Forbidden";
    return NextResponse.json(
      { type: "about:blank", title, status: decision.status, code: decision.code, retryable: false },
      { status: decision.status, headers: { "content-type": "application/problem+json" } },
    );
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/login", "/register", "/studio", "/lectures", "/teacher/:path*", "/student/:path*", "/api/v1/jobs/:path*", "/api/v1/lectures/:path*", "/api/v1/health"],
};
