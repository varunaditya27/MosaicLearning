"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";

export type User = Schemas["User"];
type Status = "loading" | "signed-out" | "signed-in";
interface Session {
  user: User | null;
  status: Status;
  /** True once the person has chosen to sign out, so screens do not treat it as an expired session. */
  leaving: boolean;
  login(email: string, password: string): Promise<User>;
  register(input: Schemas["RegisterRequest"]): Promise<User>;
  logout(): Promise<void>;
}

export const homeFor = (role: User["role"]) => (role === "teacher" ? "/teacher" : "/student");

const Ctx = createContext<Session | null>(null);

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
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<Status>("loading");
  const [leaving, setLeaving] = useState(false);

  const settle = useCallback((next: User | null) => {
    setUser(next);
    setStatus(next ? "signed-in" : "signed-out");
    return next;
  }, []);

  useEffect(() => {
    let live = true;
    // The client renews an expired session by itself, so a plain call is enough.
    call(backend.GET("/api/v1/users/me")).then((u) => live && settle(u), () => live && settle(null));
    return () => { live = false; };
  }, [settle]);

  const value = useMemo<Session>(() => ({
    user,
    status,
    leaving,
    login: async (email, password) => settle(await call(backend.POST("/api/v1/auth/login", { params: { header: CSRF }, body: { email, password } })))!,
    register: async (input) => settle(await call(backend.POST("/api/v1/auth/register", { params: { header: CSRF }, body: input })))!,
    logout: async () => { setLeaving(true); await call(backend.POST("/api/v1/auth/logout", { params: { header: CSRF } })); settle(null); },
  }), [user, status, leaving, settle]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
