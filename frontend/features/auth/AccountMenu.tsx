"use client";

import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";
import { Glyph } from "@/components/brand/Glyph";
import { Button } from "@/components/ui/Button";
import { backend, call, CSRF, type Schemas } from "@/lib/api/client";
import { asApiError } from "@/lib/api/engine";
import { LANGUAGES } from "@/lib/copy";
import { NO_CONTEXT } from "@/hooks/useLearningContext";
import { useSession, type User } from "./session";

const ROLE = { teacher: { label: "Teacher", kind: "present" }, student: { label: "Student", kind: "practice" } } as const;

/** "Asha" gives A and "Ms. Rao" gives R: a title such as Ms., Mr. or Dr. is not part of the initials. */
export const initials = (name: string) =>
  name.trim().split(/\s+/).filter((w) => /\p{L}/u.test(w) && !/^\p{L}{1,3}\.$/u.test(w)).slice(0, 2).map((w) => w[0].toUpperCase()).join("") || "?";

/**
 * Who is signed in, as a button that opens a small panel: the account, a student's class and answer language, and
 * Sign out. A disclosure (a button with aria-expanded), not an ARIA menu: the panel holds a form, which a menu cannot.
 */
export function AccountMenu({ user }: { user: User }) {
  const { logout, logoutAll } = useSession();
  const [leaving, setLeaving] = useState(false);
  const router = useRouter();
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const panelId = useId();
  const role = ROLE[user.role];

  useEffect(() => {
    if (!open) return;
    const close = (focus: boolean) => { setOpen(false); if (focus) trigger.current?.focus(); };
    const onPointer = (e: PointerEvent) => { if (!root.current?.contains(e.target as Node)) close(false); };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(true); };
    document.addEventListener("pointerdown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("pointerdown", onPointer); document.removeEventListener("keydown", onKey); };
  }, [open]);

  return (
    <div className="account" ref={root}>
      <button ref={trigger} type="button" className="account__trigger" aria-expanded={open} aria-controls={panelId} onClick={() => setOpen(!open)}>
        <span className={`avatar kind-${role.kind}`} aria-hidden="true">{initials(user.display_name)}</span>
        <span className="account__who">
          <span className="account__name">{user.display_name}</span>
          <span className="account__role">{role.label}</span>
        </span>
        <Glyph name="chevron" className="account__chevron" />
      </button>
      {open && (
        <div id={panelId} className="account__panel" role="region" aria-label="Your account">
          <div className="account__head">
            <span className={`avatar avatar--large kind-${role.kind}`} aria-hidden="true">{initials(user.display_name)}</span>
            <div className="stack">
              <strong>{user.display_name}</strong>
              <span className="meta">{user.email}</span>
            </div>
          </div>
          {user.role === "student" && <LearningSettings />}
          <div className="account__signouts">
            <Button className="account__signout" busy={leaving}
              onClick={() => { setLeaving(true); void logout().then(() => router.replace("/login?signedout=1")); }}>
              <Glyph name="signout" /> Sign out
            </Button>
            <button type="button" className="account__signout-all" disabled={leaving}
              onClick={() => { setLeaving(true); void logoutAll().then(() => router.replace("/login?signedout=all")); }}>
              Sign out on all devices
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

/** The class Learn opens on and the language Mira answers in by default. Saved to the account, so it follows the student. */
function LearningSettings() {
  const [context, setContext] = useState<Schemas["LearningContext"] | null>(null);
  const [loadFailed, setLoadFailed] = useState(false);
  const [tries, setTries] = useState(0);
  const [saved, setSaved] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState(false);

  // Without the saved values the form would show defaults, and saving them would overwrite the student's choice.
  useEffect(() => {
    call(backend.GET("/api/v1/context", {})).then(setContext, (e) => (asApiError(e).code === "not_found" ? setContext(NO_CONTEXT) : setLoadFailed(true)));
  }, [tries]);

  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const body = { grade: Number(form.get("grade")), subject: "science", language: String(form.get("language")) as Schemas["Language"] };
    setError(false);
    setSaving(true);
    try {
      setContext(await call(backend.PUT("/api/v1/context", { params: { header: CSRF }, body })));
      setSaved(true);
    } catch {
      setError(true);
    } finally {
      setSaving(false);
    }
  }

  if (loadFailed) {
    return (
      <div className="account__settings">
        <p className="account__label"><Glyph name="sliders" /> How you learn</p>
        <p className="field-error" role="alert">Your settings did not load.</p>
        <Button small onClick={() => { setLoadFailed(false); setTries((n) => n + 1); }}>Try again</Button>
      </div>
    );
  }
  if (!context) return <div className="account__settings skeleton" aria-busy="true" aria-label="Loading your settings" />;
  return (
    <form className="account__settings" onSubmit={(e) => void save(e)} onChange={() => setSaved(false)}>
      <p className="account__label"><Glyph name="sliders" /> How you learn</p>
      <div className="account__fields">
        <div className="field">
          <label htmlFor="acc-grade">My class</label>
          <select id="acc-grade" name="grade" defaultValue={context.grade}>
            {[6, 7, 8, 9, 10].map((g) => <option key={g} value={g}>Class {g}</option>)}
          </select>
        </div>
        <div className="field">
          <label htmlFor="acc-lang">Mira answers in</label>
          <select id="acc-lang" name="language" defaultValue={context.language}>
            {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
          </select>
        </div>
      </div>
      <div className="actions">
        <Button type="submit" small variant="primary" busy={saving}>{saving ? "Saving…" : "Save"}</Button>
        {saved && <span className="meta" role="status"><Glyph name="check" className="inline-glyph" /> Saved</span>}
        {error && <span className="field-error" role="alert">Could not save. Try again.</span>}
      </div>
    </form>
  );
}
