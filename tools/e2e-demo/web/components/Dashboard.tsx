"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { api, errorMessage, type Lecture } from "@/lib/api";
import { duration, FORMAT_LABEL, LANGUAGE_LABEL, relativeTime } from "@/lib/format";
import { usePoll } from "@/hooks/usePoll";
import { PageHeader } from "./PageHeader";
import { Alert, Avatar, Card, EmptyState, QualityBadge, Spinner, StatusBadge } from "./ui";

const STEPS = ["Upload a recording", "Review the transcript", "Generate materials", "Teach with them"];

function Kpi({ label, value, hint, color }: { label: string; value: number; hint: string; color: string }) {
  return (
    <div className="rounded-[22px] border border-line bg-surface px-5 py-4">
      <div className="flex items-center justify-between">
        <p className="text-sm text-muted">{label}</p>
        <span className="size-2.5 rounded-full" style={{ background: color }} />
      </div>
      <p className="mt-2 text-[28px] font-semibold tabular-nums tracking-tight">{value}</p>
      <p className="text-xs text-muted">{hint}</p>
    </div>
  );
}

const newLectureLink = (
  <Link href="/lectures/new"
    className="inline-flex items-center gap-2 rounded-full bg-accent px-5 py-2.5 text-[15px] font-medium text-white shadow-[0_6px_16px_-6px_rgba(20,120,230,0.6)] hover:brightness-110">
    <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="2.2" aria-hidden><path d="M12 5v14M5 12h14" strokeLinecap="round" /></svg>
    New lecture
  </Link>
);

export function Dashboard() {
  const router = useRouter();
  const { data, error } = usePoll((s) => api.listLectures(s), { intervalMs: 2500 });
  const lectures = data?.items ?? [];
  const count = (s: Lecture["status"][]) => lectures.filter((l) => s.includes(l.status)).length;
  const live = lectures.some((l) => l.status === "transcribing" || l.status === "generating");

  return (
    <>
      <PageHeader crumbs={[{ label: "Workspace", href: "/" }, { label: "Lectures" }]} actions={newLectureLink} />

      <section className="hero mb-8 overflow-hidden rounded-[24px] p-6 text-white sm:p-8">
        <div className="grid gap-6 lg:grid-cols-[1fr_260px]">
          <div>
            <h1 className="text-2xl font-semibold tracking-tight sm:text-[26px]">Turn recorded lectures into classroom materials</h1>
            <ul className="mt-3 flex flex-wrap gap-2">
              {["Transcription", "Speaker labels", "Notes", "Quizzes", "Slides"].map((t) => (
                <li key={t} className="rounded-lg border border-white/35 px-2.5 py-1 text-[13px]">{t}</li>
              ))}
            </ul>
            <p className="mt-8 max-w-xl text-sm leading-relaxed text-white/85">
              Upload a short recording, check the transcript, then generate study materials from it. Nothing is generated until you confirm.
            </p>
          </div>
          <ol className="space-y-2.5">
            {STEPS.map((s, i) => (
              <li key={s} className="flex items-center gap-2.5 rounded-full border border-white/30 bg-white/10 px-4 py-2.5 text-sm backdrop-blur-sm">
                <span className="grid size-5 place-items-center rounded-full bg-white/90 text-[11px] font-semibold text-accent">{i + 1}</span>{s}
              </li>
            ))}
          </ol>
        </div>
      </section>

      <div className="mb-8 grid grid-cols-2 gap-4 lg:grid-cols-4">
        <Kpi label="Total lectures" value={lectures.length} hint="Kept in memory" color="#1478e6" />
        <Kpi label="In progress" value={count(["transcribing", "generating"])} hint="Transcribing or generating" color="#0ea5e9" />
        <Kpi label="Awaiting review" value={count(["transcribed"])} hint="Transcript ready to confirm" color="#f5b72f" />
        <Kpi label="Materials ready" value={count(["ready"])} hint="Notes, quizzes, slides" color="#34c06a" />
      </div>

      {error != null && !data && <div className="mb-4"><Alert tone="red" title="Could not load lectures">{errorMessage(error)}</Alert></div>}

      <Card title="All lectures" action={live ? <span className="flex items-center gap-2 text-xs text-muted"><Spinner className="size-3" />Live</span> : null}>
        {!data && !error ? (
          <div className="flex items-center justify-center gap-2 py-16 text-sm text-muted"><Spinner />Loading</div>
        ) : lectures.length === 0 ? (
          <EmptyState title="No lectures yet" action={newLectureLink}>
            Upload a short audio clip to see the whole pipeline: transcription, your review, then generated materials.
          </EmptyState>
        ) : (
          <div className="overflow-x-auto px-2 pb-2">
            <table className="w-full min-w-[760px] text-left text-[15px]">
              <thead>
                <tr className="text-xs uppercase tracking-wide text-muted">
                  <th className="px-4 py-3 font-medium">Lecture</th>
                  <th className="px-3 py-3 font-medium">Language</th>
                  <th className="px-3 py-3 font-medium">Duration</th>
                  <th className="px-3 py-3 font-medium">Quality</th>
                  <th className="px-3 py-3 font-medium">Materials</th>
                  <th className="px-3 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 text-right font-medium">Created</th>
                </tr>
              </thead>
              <tbody>
                {lectures.map((l) => (
                  <tr key={l.id} onClick={() => router.push(`/lectures/${l.id}`)} className="cursor-pointer border-t border-line hover:bg-surface-2/70">
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-3">
                        <Avatar name={l.title} size={38} />
                        <div className="min-w-0">
                          <Link href={`/lectures/${l.id}`} className="block truncate font-medium text-ink hover:text-accent" onClick={(e) => e.stopPropagation()}>{l.title}</Link>
                          <p className="font-mono text-xs text-muted">{l.id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-3 py-3">{LANGUAGE_LABEL[l.language]}</td>
                    <td className="px-3 py-3 tabular-nums">{duration(l.duration_seconds)}</td>
                    <td className="px-3 py-3"><QualityBadge flag={l.quality_flag} /></td>
                    <td className="px-3 py-3 text-muted">{l.generation ? l.generation.formats.map((f) => FORMAT_LABEL[f]).join(", ") : "—"}</td>
                    <td className="px-3 py-3"><StatusBadge status={l.status} /></td>
                    <td className="px-4 py-3 text-right text-muted">{relativeTime(l.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </>
  );
}
