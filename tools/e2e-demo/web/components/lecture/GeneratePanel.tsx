"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { api, errorMessage, problemMessage, type Format, type Language, type Lecture, type Material } from "@/lib/api";
import { ENGINE_STAGE, FORMAT_LABEL, FORMATS, LANGUAGES } from "@/lib/format";
import { Alert, Avatar, Button, cx, InfoDot, inputClass, SegmentMeter, Spinner } from "../ui";

const select = cx(inputClass, "py-2 text-[13px]");

function avgScore(m: Material) {
  const v = Object.values(m.review.scores);
  return v.length ? (v.reduce((a, b) => a + b, 0) / v.length) * 100 : 0;
}

/** The floating side card: choose formats and generate, then the list of materials with their review score. */
export function GenerateCard({ lecture, materials, onStarted, onOpenMaterial, onCopyLink, onDelete }: {
  lecture: Lecture;
  materials: Material[] | null;
  onStarted: (l: Lecture) => void;
  onOpenMaterial: (index: number) => void;
  onCopyLink: () => void;
  onDelete: () => void;
}) {
  const prev = lecture.generation;
  const [grade, setGrade] = useState(prev?.grade ?? 8);
  const [subject, setSubject] = useState(prev?.subject ?? "science");
  const [language, setLanguage] = useState<Language>(prev?.output_language ?? lecture.language);
  const [formats, setFormats] = useState<Format[]>(prev?.formats ?? ["notes", "quiz", "slides"]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const isVideo = (f: Format) => FORMATS.find((x) => x.id === f)?.video ?? false;
  const allowed = (f: Format) => language === "en" || !isVideo(f);
  const chosen = formats.filter(allowed);
  const canGenerate = lecture.status === "transcribed" || lecture.status === "ready";
  const generating = lecture.status === "generating";
  const failed = prev?.status === "failed" || prev?.status === "cancelled";

  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      onStarted(await api.generate(lecture.id, { grade, subject: subject.trim().toLowerCase(), output_language: language, formats: chosen }));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <section className="rounded-[26px] border border-line bg-surface shadow-[0_24px_60px_-24px_rgba(15,40,90,0.35)]">
      <div className="p-6">
        <h2 className="flex items-center gap-2 text-[19px] font-semibold">
          {lecture.status === "ready" ? "Generate again" : "Generate materials"}
          <InfoDot label="Nothing is generated until you confirm. Uses the edited transcript if you edited it." />
        </h2>

        {generating ? (
          <div className="mt-5 space-y-3 rounded-2xl bg-surface-2 p-4">
            <p className="flex items-center gap-2.5 text-sm font-medium"><Spinner className="text-accent" />{ENGINE_STAGE[prev?.stage ?? "queued"] ?? prev?.stage}</p>
            <div className="h-1.5 overflow-hidden rounded-full bg-white"><div className="h-full w-1/3 animate-pulse rounded-full bg-accent" /></div>
            <p className="text-xs text-muted">Each draft is checked by an automatic reviewer and rewritten if it falls short.</p>
          </div>
        ) : !canGenerate ? (
          <p className="mt-4 text-sm text-muted">Available once the transcript is ready for review.</p>
        ) : (
          <form onSubmit={submit} className="mt-5 space-y-4">
            {failed && <Alert tone="red" title="The last generation did not finish">{prev?.error ? problemMessage(prev.error) : "It was cancelled."}</Alert>}
            <div className="flex items-start gap-3">
              <div className="flex min-h-[54px] flex-1 flex-wrap items-center gap-1.5 rounded-[18px] border border-line px-2.5 py-2" aria-label="Selected formats">
                {chosen.length === 0 && <span className="px-1.5 text-sm text-muted">Pick formats below</span>}
                {chosen.map((f) => (
                  <span key={f} className="flex items-center gap-1.5 rounded-full bg-surface-2 py-1 pl-1 pr-2.5 text-sm font-medium">
                    <Avatar name={FORMAT_LABEL[f]} size={24} />
                    {FORMAT_LABEL[f]}
                    <button type="button" onClick={() => setFormats((c) => c.filter((x) => x !== f))} aria-label={`Remove ${FORMAT_LABEL[f]}`}
                      className="text-muted hover:text-ink">×</button>
                  </span>
                ))}
              </div>
              <Button type="submit" className="h-[54px] shrink-0 px-6 text-[15px]" disabled={busy || chosen.length === 0}>{busy ? <Spinner /> : "Generate"}</Button>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {FORMATS.filter((f) => !chosen.includes(f.id)).map((f) => (
                <button key={f.id} type="button" disabled={!allowed(f.id)} title={f.hint}
                  onClick={() => setFormats((c) => [...c, f.id])}
                  className="rounded-full border border-dashed border-line px-3 py-1 text-xs font-medium text-muted transition hover:border-accent hover:text-accent disabled:cursor-not-allowed disabled:opacity-40">
                  + {f.label}
                </button>
              ))}
            </div>
            <div className="grid grid-cols-3 gap-2">
              <select aria-label="Grade" className={select} value={grade} onChange={(e) => setGrade(Number(e.target.value))}>
                {Array.from({ length: 12 }, (_, i) => i + 1).map((g) => <option key={g} value={g}>Grade {g}</option>)}
              </select>
              <input aria-label="Subject" className={select} value={subject} onChange={(e) => setSubject(e.target.value)}
                pattern="[a-z0-9]+(-[a-z0-9]+)*" title="Lowercase slug, e.g. science" required />
              <select aria-label="Output language" className={select} value={language} onChange={(e) => setLanguage(e.target.value as Language)}>
                {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.label}</option>)}
              </select>
            </div>
            {error && <Alert tone="red" title="Could not start">{error}</Alert>}
          </form>
        )}

        {materials && materials.length > 0 && (
          <>
            <p className="mb-3 mt-7 text-[15px] font-medium">Materials on this lecture</p>
            <ul className="space-y-1">
              {materials.map((m, i) => {
                const score = avgScore(m);
                return (
                  <li key={m.format}>
                    <button onClick={() => onOpenMaterial(i)} className="flex w-full items-center gap-3 rounded-2xl px-2 py-2.5 text-left transition hover:bg-surface-2">
                      <Avatar name={FORMAT_LABEL[m.format]} size={44} />
                      <span className="min-w-0 flex-1">
                        <span className="block text-[16px] font-medium">{FORMAT_LABEL[m.format]}</span>
                        <span className="block text-sm text-muted">{m.review.passed ? "Review passed" : "Review flagged"} · {m.review.attempts} {m.review.attempts === 1 ? "attempt" : "attempts"}</span>
                      </span>
                      <SegmentMeter value={score} tone={m.review.passed ? "green" : "amber"} />
                      <span className="w-10 text-right text-sm font-medium tabular-nums">{Math.round(score)}%</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </>
        )}
      </div>
      <footer className="flex items-center justify-between gap-2 border-t border-line px-6 py-4 text-[15px] text-muted">
        <button onClick={onCopyLink} className="flex items-center gap-2 hover:text-ink">
          <svg viewBox="0 0 24 24" className="size-[18px]" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden><path d="M10 14a4 4 0 005.7 0l3-3a4 4 0 00-5.7-5.7l-1 1M14 10a4 4 0 00-5.7 0l-3 3a4 4 0 005.7 5.7l1-1" strokeLinecap="round" /></svg>
          Copy link
        </button>
        <Link href="/" className="flex items-center gap-2 hover:text-ink">
          <svg viewBox="0 0 24 24" className="size-[18px]" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden><path d="M4 6h16M4 12h16M4 18h16" strokeLinecap="round" /></svg>
          All lectures
        </Link>
        <button onClick={onDelete} className="flex items-center gap-2 hover:text-[#c42b2b]">
          <svg viewBox="0 0 24 24" className="size-[18px]" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden><path d="M4 7h16M10 11v6M14 11v6M6 7l1 13h10l1-13M9 7V4h6v3" strokeLinecap="round" strokeLinejoin="round" /></svg>
          Delete
        </button>
      </footer>
    </section>
  );
}
