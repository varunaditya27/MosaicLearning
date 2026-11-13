import type { Lecture } from "@/lib/api";
import { duration, LANGUAGE_LABEL, percent } from "@/lib/format";
import { cx } from "../ui";

const STEPS = ["Transcribe audio", "Review transcript", "Generate materials", "Materials ready"];

function stepIndex(l: Lecture): number {
  return { transcribing: 0, failed: 0, transcribed: 1, generating: 2, ready: 4 }[l.status];
}

export function Hero({ lecture }: { lecture: Lecture }) {
  const current = stepIndex(lecture);
  const tags = [
    lecture.model === "english" ? "English model" : "Indian-language model",
    lecture.engine ?? null,
    lecture.transcript_edited ? "Edited transcript" : null,
    ...(lecture.generation?.formats.length ? [`${lecture.generation.formats.length} formats`] : []),
  ].filter(Boolean) as string[];

  return (
    <section className="hero relative overflow-hidden rounded-[24px] p-6 text-white sm:p-8">
      <div className="grid gap-6 lg:grid-cols-[1fr_250px]">
        <div className="flex min-h-[170px] flex-col">
          <h1 className="text-2xl font-semibold tracking-tight sm:text-[26px]">{lecture.title}</h1>
          <ul className="mt-3 flex flex-wrap gap-2">
            {tags.map((t) => <li key={t} className="rounded-lg border border-white/35 px-2.5 py-1 text-[13px] text-white/95">{t}</li>)}
          </ul>
          <div className="mt-auto flex flex-wrap items-center gap-x-3 gap-y-1 pt-8 text-sm text-white/90">
            <span className="flex items-center gap-1.5">
              <span className="grid size-5 place-items-center rounded-md bg-white/90 text-[10px] font-bold text-accent">{lecture.language.toUpperCase()}</span>
              {LANGUAGE_LABEL[lecture.language]}
            </span>
            <span aria-hidden>•</span>
            <span>{duration(lecture.duration_seconds)}</span>
            {lecture.overall_confidence != null && (
              <>
                <span aria-hidden>•</span>
                <span className="flex items-center gap-1">
                  <svg viewBox="0 0 24 24" className="size-4 fill-white" aria-hidden><path d="M12 2l3 6.5 7 .9-5.2 4.8 1.4 7L12 17.8 5.8 21.2l1.4-7L2 9.4l7-.9z" /></svg>
                  {percent(lecture.overall_confidence)} confidence
                </span>
              </>
            )}
          </div>
        </div>
        <ol className="space-y-2.5" aria-label="Pipeline">
          {STEPS.map((s, i) => {
            const done = i < current;
            const active = i === current;
            const failed = lecture.status === "failed" && i === 0;
            return (
              <li key={s} aria-current={active ? "step" : undefined}
                className={cx("flex items-center gap-2.5 rounded-full border px-4 py-2.5 text-sm backdrop-blur-sm",
                  failed ? "border-white/60 bg-[#ef4444]/40" : active ? "border-white/70 bg-white/25 font-medium" : done ? "border-white/30 bg-white/15" : "border-white/20 bg-white/5 text-white/70")}>
                {done ? (
                  <svg viewBox="0 0 24 24" className="size-3.5 shrink-0" fill="none" stroke="currentColor" strokeWidth="3" aria-hidden><path d="M5 12l5 5L20 7" strokeLinecap="round" strokeLinejoin="round" /></svg>
                ) : (
                  <span className={cx("size-1.5 shrink-0 rounded-full bg-white", active && "animate-pulse")} />
                )}
                {failed ? "Transcription failed" : s}
              </li>
            );
          })}
        </ol>
      </div>
    </section>
  );
}
