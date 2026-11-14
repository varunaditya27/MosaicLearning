"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { ApiError } from "@/lib/api/engine";

export type User = Schemas["User"];
type Status = "loading" | "signed-out" | "signed-in";
interface Session {
  user: User | null;
  status: Status;
  login(email: string, password: string): Promise<User>;
  register(input: Schemas["RegisterRequest"]): Promise<User>;
  logout(): Promise<void>;
}

export const homeFor = (role: User["role"]) => (role === "teacher" ? "/teacher" : "/student");

const Ctx = createContext<Session | null>(null);

export function useSession(): Session {
  const value = useContext(Ctx);
  if (!value) throw new Error("useSession needs a SessionProvider");
  return value;
}

/** Who is signed in. The session cookie is httpOnly, so the page learns it only by asking /users/me. */
export function SessionProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [status, setStatus] = useState<Status>("loading");

  const settle = useCallback((next: User | null) => {
    setUser(next);
    setStatus(next ? "signed-in" : "signed-out");
    return next;
  }, []);

  useEffect(() => {
    let live = true;
    (async () => {
      try {
        return await call(backend.GET("/api/v1/users/me"));
      } catch (e) {
        if (!(e instanceof ApiError) || e.code !== "unauthenticated") throw e;
        // shortcut: the session is renewed only when a page loads, not mid-use; upgrade to a retry in the client if sessions feel short
        await call(backend.POST("/api/v1/auth/refresh", { params: { header: CSRF } }));
        return await call(backend.GET("/api/v1/users/me"));
      }
    })().then((u) => live && settle(u), () => live && settle(null));
    return () => { live = false; };
  }, [settle]);

  const value = useMemo<Session>(() => ({
    user,
    status,
    login: async (email, password) => settle(await call(backend.POST("/api/v1/auth/login", { params: { header: CSRF }, body: { email, password } })))!,
    register: async (input) => settle(await call(backend.POST("/api/v1/auth/register", { params: { header: CSRF }, body: input })))!,
    logout: async () => { await call(backend.POST("/api/v1/auth/logout", { params: { header: CSRF } })); settle(null); },
  }), [user, status, settle]);

  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}
