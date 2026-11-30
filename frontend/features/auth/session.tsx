"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";

export type User = Schemas["User"];
/** `unreachable`: the backend could not be asked, which is not the same as being signed out. */
type Status = "loading" | "signed-out" | "signed-in" | "unreachable";
/** Why a signed-in person is now signed out: they chose it here or in another tab, on this device or all, or the session ended. */
export type Ended = "one" | "all" | "expired" | null;
interface Session {
  user: User | null;
  status: Status;
  ended: Ended;
  login(email: string, password: string): Promise<User>;
  register(input: Schemas["RegisterRequest"]): Promise<User>;
  /** Ends this browser's session. The page forgets the person even if the server cannot be reached. */
  logout(): Promise<void>;
  /** Ends every session of the person, on every device. */
  logoutAll(): Promise<void>;
  /** Asks the backend again, after it could not be reached. */
  recheck(): void;
}

export const homeFor = (role: User["role"]) => (role === "teacher" ? "/teacher" : "/student");

const Ctx = createContext<Session | null>(null);
// Tabs of this site tell each other about a sign-out, so a tab left open does not keep showing the account.
const CHANNEL = "mosaic-session";
// The last answer, kept in memory only. Each area of the app has its own provider, so moving from sign-in to a portal
// page starts from what is already known instead of a blank wait; the provider still checks again in the background.
let known: User | null | undefined;

/** The mascot is for students and visitors, never for a signed-in teacher. Outside a SessionProvider (the landing page) nobody is known, so it shows. */
export function useMascotAllowed(): boolean {
  const session = useContext(Ctx);
  return !session || (session.status === "signed-out" || session.user?.role === "student");
}

export function useSession(): Session {
  const value = useContext(Ctx);
  if (!value) throw new Error("useSession needs a SessionProvider");
  return value;
}

/** Who is signed in. The session cookie is httpOnly, so the page learns it only by asking /users/me. */
export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(known ?? null);
  const [status, setStatus] = useState<Status>(known === undefined ? "loading" : known ? "signed-in" : "signed-out");
  const [ended, setEnded] = useState<Ended>(null);
  const [tick, setTick] = useState(0);

  const settle = useCallback((next: User | null, why: Ended = null) => {
    known = next;
    setUser(next);
    setStatus(next ? "signed-in" : "signed-out");
    setEnded(next ? null : why);
    return next;
  }, []);

  // Checked on opening, when the tab comes back into view (the session may have ended meanwhile), and when the
  // browser restores the page from its back-forward cache.
  useEffect(() => {
    let live = true;
    const check = () => call(backend.GET("/api/v1/users/me")).then(
      (u) => live && settle(u),
      (e) => {
        if (!live) return;
        if (asApiError(e).code === "unauthenticated") settle(null, known ? "expired" : null);
        else if (!known) setStatus("unreachable");
      },
    );
    void check();
    const onVisible = () => { if (document.visibilityState === "visible") void check(); };
    const onShow = (e: PageTransitionEvent) => { if (e.persisted) void check(); };
    document.addEventListener("visibilitychange", onVisible);
    window.addEventListener("pageshow", onShow);
    return () => {
      live = false;
      document.removeEventListener("visibilitychange", onVisible);
      window.removeEventListener("pageshow", onShow);
    };
  }, [settle, tick]);

  useEffect(() => {
    const channel = new BroadcastChannel(CHANNEL);
    channel.onmessage = (e: MessageEvent<Ended>) => settle(null, e.data);
    return () => channel.close();
  }, [settle]);

  const signOut = useCallback(async (path: "/api/v1/auth/logout" | "/api/v1/auth/logout-all", why: Ended) => {
    try {
      await call(backend.POST(path, { params: { header: CSRF } }));
    } catch {
      // Signed out here regardless: the person asked to leave, and an unreachable server must not keep them in.
    } finally {
      settle(null, why);
      const channel = new BroadcastChannel(CHANNEL);
      channel.postMessage(why);
      channel.close();
    }
  }, [settle]);

  const value = useMemo<Session>(() => ({
    user,
    status,
    ended,
    login: async (email, password) => settle(await call(backend.POST("/api/v1/auth/login", { params: { header: CSRF }, body: { email, password } })))!,
    register: async (input) => settle(await call(backend.POST("/api/v1/auth/register", { params: { header: CSRF }, body: input })))!,
    logout: () => signOut("/api/v1/auth/logout", "one"),
    logoutAll: () => signOut("/api/v1/auth/logout-all", "all"),
    recheck: () => { setStatus("loading"); setTick((n) => n + 1); },
  }), [user, status, ended, settle, signOut]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
