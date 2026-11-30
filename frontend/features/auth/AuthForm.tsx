"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { Companion } from "@/components/companion/Companion";
import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";
import { asApiError } from "@/lib/api/engine";
import { safeNext } from "@/lib/access.mjs";
import { fieldMessages, portalMessage } from "@/lib/copy";
import { homeFor, useSession, type User } from "./session";

type Role = User["role"];

/** What each tab says. The panel beside the form changes with the tab, so each person sees their own side of the app. */
const SIDES: Record<Role, { kind: string; name: string; headline: string; signIn: string; signUp: string; steps: { title: string; text: string }[] }> = {
  teacher: {
    kind: "kind-present", name: "Teacher", headline: "Make study material from any lecture",
    signIn: "Sign in to make and review material.", signUp: "Make material from your lectures and share it with your classes.",
    steps: [
      { title: "Add a lecture", text: "Paste the text, or upload the audio." },
      { title: "We make the material", text: "Notes, a quiz, slides and videos." },
      { title: "You review and share", text: "Approve it, then share it with your classes." },
    ],
  },
  student: {
    kind: "kind-practice", name: "Student", headline: "Study with your class",
    signIn: "Sign in to study what your teacher shares.", signUp: "Join your teacher's class and study what they share.",
    steps: [
      { title: "Join your class", text: "Enter the code your teacher gives you." },
      { title: "Study what is shared", text: "Notes, slides and quizzes that mark your answers." },
      { title: "Ask Mira", text: "Ask about your textbook in your language. Answers show the pages." },
    ],
  },
};
/** Seeded development accounts (docs/DEV-CREDENTIALS.md). The values are public. */
const DEMO: Record<Role, { email: string; password: string }> = {
  teacher: { email: "teacher@mosaic.test", password: "mosaic123" },
  student: { email: "student@mosaic.test", password: "mosaic123" },
};
const TILES = [{ name: "Notes", kind: "kind-read" }, { name: "Quiz", kind: "kind-practice" }, { name: "Slides", kind: "kind-present" }, { name: "Video", kind: "kind-watch" }];

/** Only same-site paths are followed after sign-in, so a crafted link cannot send someone elsewhere. */

/** Sign-in and sign-up: the form on one side, and on the other what the app does for the chosen kind of person. */
export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { user, status, login, register, logout } = useSession();
  const router = useRouter();
  const params = useSearchParams();
  const next = safeNext(params.get("next"));
  const [role, setRole] = useState<Role>("teacher");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const signingIn = useRef(false);
  const emailField = useRef<HTMLInputElement>(null);
  const passwordField = useRef<HTMLInputElement>(null);
  const creating = mode === "register";
  const side = SIDES[role];

  // Someone who is already signed in has nothing to do here. While a sign-in is being checked, this waits.
  useEffect(() => {
    if (user && !signingIn.current) router.replace(next ?? homeFor(user.role));
  }, [user, next, router]);
  useEffect(() => { emailField.current?.focus(); }, []);

  function fail(found: Record<string, string>) {
    setErrors(found);
    const first = Object.keys(found)[0];
    if (first) document.getElementById(first === "display_name" ? "name" : first)?.focus();
  }

  function fillDemo(who: Role) {
    setRole(who);
    setErrors({});
    setFormError(null);
    if (emailField.current) emailField.current.value = DEMO[who].email;
    if (passwordField.current) passwordField.current.value = DEMO[who].password;
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).trim();
    const password = String(form.get("password"));
    const name = String(form.get("name") ?? "").trim();
    setFormError(null);

    const found: Record<string, string> = {};
    if (creating && !name) found.display_name = "Enter your name.";
    if (!/^\S+@\S+\.\S+$/.test(email)) found.email = "Enter a valid email address.";
    if (!password) found.password = creating ? "Choose a password." : "Enter your password.";
    else if (creating && password.length < 8) found.password = "Use a password with at least 8 characters.";
    if (Object.keys(found).length) return fail(found);

    setErrors({});
    setBusy(true);
    signingIn.current = true;
    try {
      const person = creating ? await register({ email, password, display_name: name, role }) : await login(email, password);
      if (!creating && person.role !== role) {
        await logout();
        setFormError(`That is a ${person.role} account. Choose the ${SIDES[person.role].name} tab to sign in.`);
        setBusy(false);
        signingIn.current = false;
        return;
      }
      router.replace(next ?? homeFor(person.role));
    } catch (e) {
      const problem = asApiError(e);
      const perField = fieldMessages(problem);
      if (Object.keys(perField).length) fail(perField);
      else setFormError(portalMessage(problem, creating
        ? { conflict: "An account with this email already exists. Sign in instead." }
        : {
          unauthenticated: "Wrong email or password. Check them and try again.",
          rate_limited: `Too many wrong passwords for this account. Try again in ${Math.ceil((problem.problem.retry_after_seconds ?? 900) / 60)} minutes.`,
        }));
      setBusy(false);
      signingIn.current = false;
    }
  }

  const signedOut = params.get("signedout");
  const note = signedOut === "all" ? "You have been signed out on all your devices."
    : signedOut ? "You have been signed out."
      : params.get("expired") ? "Your session ended. Sign in again to carry on where you were."
        : next ? "Please sign in to continue." : null;
  const bind = (field: string) => (errors[field] ? { "aria-invalid": true, "aria-describedby": `${field}-error` } : {});
  const message = (field: string) => (errors[field] ? <p className="field-error" id={`${field}-error`}>{errors[field]}</p> : null);

  return (
    <>
      <Masthead />
      <main id="main" className="container auth">
        <div className={`auth-layout ${side.kind}`}>
          <aside className="auth-panel" aria-labelledby="panel-title">
            <div className="auth-art" aria-hidden="true">
              {TILES.map((t, i) => <span key={t.name} className={`auth-tile ${t.kind}`} style={{ "--i": i } as React.CSSProperties}>{t.name}</span>)}
            </div>
            {role === "student" && <Companion mood={formError ? "oops" : busy ? "thinking" : "hello"} className="auth-panel__companion" />}
            <h2 id="panel-title" key={role}>{side.headline}</h2>
            <ol className="auth-steps" key={`${role}-steps`}>
              {side.steps.map((step, i) => (
                <li key={step.title} style={{ "--i": i } as React.CSSProperties}>
                  <strong>{step.title}</strong>
                  <span>{step.text}</span>
                </li>
              ))}
            </ol>
          </aside>

          <section className="auth-card" aria-labelledby="auth-title">
            <div className="tabs-pill auth-tabs" role="group" aria-label="I am a">
              {(Object.keys(SIDES) as Role[]).map((r) => (
                <button key={r} type="button" aria-pressed={role === r} onClick={() => { setRole(r); setFormError(null); }}>{SIDES[r].name}</button>
              ))}
            </div>
            <div>
              <h1 id="auth-title">{creating ? "Create your account" : "Welcome back"}</h1>
              <p className="auth-lead">{creating ? side.signUp : side.signIn}</p>
            </div>
            {note && <p className="well auth-note" role="status">{note}</p>}

            <form className="form" onSubmit={submit} noValidate>
              {creating && (
                <div className="field">
                  <label htmlFor="name">Your name</label>
                  <input id="name" name="name" type="text" maxLength={80} autoComplete="name" {...bind("display_name")} />
                  {message("display_name")}
                </div>
              )}
              <div className="field">
                <label htmlFor="email">Email</label>
                <input id="email" name="email" type="email" ref={emailField} autoComplete="email" {...bind("email")} />
                {message("email")}
              </div>
              <div className="field">
                <label htmlFor="password">Password{creating && <span className="meta"> (at least 8 characters)</span>}</label>
                <div className="password-field">
                  <input id="password" name="password" ref={passwordField} type={showPassword ? "text" : "password"}
                    autoComplete={creating ? "new-password" : "current-password"} {...bind("password")} />
                  <button type="button" className="show-password" aria-pressed={showPassword} onClick={() => setShowPassword(!showPassword)}>
                    {showPassword ? "Hide" : "Show"}<span className="visually-hidden"> password</span>
                  </button>
                </div>
                {message("password")}
              </div>
              {formError && <p className="field-error" role="alert">{formError}</p>}
              <Button type="submit" variant="primary" className="btn--wide" busy={busy} disabled={status === "loading"}>
                {busy ? (creating ? "Creating your account…" : "Signing in…") : creating ? "Create account" : "Sign in"}
              </Button>
              {!creating && (
                <div className="actions auth-demo">
                  <Button small onClick={() => fillDemo("teacher")}>Demo teacher</Button>
                  <Button small onClick={() => fillDemo("student")}>Demo student</Button>
                </div>
              )}
            </form>

            <p className="meta">
              {creating ? "Already have an account? " : "New here? "}
              <Link href={creating ? "/login" : "/register"}>{creating ? "Sign in" : "Create an account"}</Link>
            </p>
          </section>
        </div>
      </main>
    </>
  );
}
