"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";
import { asApiError } from "@/lib/api/engine";
import { portalMessage } from "@/lib/copy";
import { urlParam } from "@/lib/url";
import { homeFor, useSession, type User } from "./session";

type Role = User["role"];
const ROLES: { id: Role; name: string; hint: string; kind: string }[] = [
  { id: "teacher", name: "Teacher", hint: "Make material from a lecture, review it, and share it with your classes.", kind: "kind-present" },
  { id: "student", name: "Student", hint: "Join your teacher's class and study what they share.", kind: "kind-practice" },
];

/** Only same-site paths are followed after sign-in, so a crafted link cannot send someone elsewhere. */
const safeNext = (next: string | null) => (next && next.startsWith("/") && !next.startsWith("//") ? next : null);

/** Sign-in and sign-up share one shell: a centred card on the paper. */
export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { user, status, login, register } = useSession();
  const router = useRouter();
  const [role, setRole] = useState<Role>("student");
  const [message, setMessage] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const creating = mode === "register";

  useEffect(() => {
    if (user) router.replace(safeNext(urlParam("next")) ?? homeFor(user.role));
  }, [user, router]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).trim();
    const password = String(form.get("password"));
    setBusy(true);
    setMessage(null);
    try {
      if (creating) await register({ email, password, display_name: String(form.get("name")).trim(), role });
      else await login(email, password);
    } catch (e) {
      setMessage(portalMessage(asApiError(e), creating
        ? { conflict: "An account with this email already exists. Sign in instead." }
        : { unauthenticated: "Wrong email or password." }));
      setBusy(false);
    }
  }

  return (
    <>
      <Masthead />
      <main className="container auth">
        <section className="auth-card" aria-labelledby="auth-title">
          <h1 id="auth-title">{creating ? "Create your account" : "Welcome back"}</h1>
          <form className="form" onSubmit={submit}>
            {creating && (
              <>
                <fieldset className="field">
                  <legend>I am a</legend>
                  <div className="role-pick">
                    {ROLES.map((r) => (
                      <label key={r.id} className={`role ${r.kind}`}>
                        <input type="radio" name="role" value={r.id} checked={role === r.id} onChange={() => setRole(r.id)} />
                        <span className="role-name">{r.name}</span>
                        <span className="meta">{r.hint}</span>
                      </label>
                    ))}
                  </div>
                </fieldset>
                <div className="field">
                  <label htmlFor="name">Your name</label>
                  <input id="name" name="name" type="text" required maxLength={80} autoComplete="name" />
                </div>
              </>
            )}
            <div className="field">
              <label htmlFor="email">Email</label>
              <input id="email" name="email" type="text" inputMode="email" required autoComplete="email" />
            </div>
            <div className="field">
              <label htmlFor="password">Password{creating && <span className="meta"> (8 or more characters)</span>}</label>
              <input id="password" name="password" type="password" required minLength={creating ? 8 : undefined}
                autoComplete={creating ? "new-password" : "current-password"} />
            </div>
            {message && <p className="field-error" role="alert">{message}</p>}
            <Button type="submit" variant="primary" disabled={busy || status === "loading"}>{creating ? "Create account" : "Sign in"}</Button>
          </form>
          <p className="meta">
            {creating ? "Already have an account? " : "New here? "}
            <Link href={creating ? "/login" : "/register"}>{creating ? "Sign in" : "Create an account"}</Link>
          </p>
        </section>
      </main>
    </>
  );
}
