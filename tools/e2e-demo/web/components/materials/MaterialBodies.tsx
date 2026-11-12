"use client";

import { useState } from "react";
import type { QuizBody, QuizQuestion, SlidesBody, TextBody, VideoBody } from "@/lib/api";
import { Badge, Button, cx } from "../ui";
import { Markdown } from "./Markdown";

export function TextMaterial({ body }: { body: TextBody }) {
  return (
    <article className="space-y-6">
      <h3 className="text-xl font-semibold tracking-tight">{body.title}</h3>
      {body.sections.map((s, i) => (
        <section key={i}>
          <h4 className="mb-1 text-sm font-semibold uppercase tracking-wide text-accent-text">{s.heading}</h4>
          <Markdown>{s.body_md}</Markdown>
        </section>
      ))}
    </article>
  );
}

function answerText(q: QuizQuestion): string {
  if (q.type === "mcq") return q.options[q.answer_index] ?? "";
  if (q.type === "true_false") return q.answer ? "True" : "False";
  return q.answer;
}

function Question({ q, n }: { q: QuizQuestion; n: number }) {
  const [shown, setShown] = useState(false);
  const label = { mcq: "Multiple choice", true_false: "True / false", short_answer: "Short answer" }[q.type];
  return (
    <li className="rounded-lg border border-line p-4">
      <div className="mb-2 flex items-center gap-2">
        <span className="grid size-6 place-items-center rounded-md bg-surface-2 text-xs font-semibold">{n}</span>
        <Badge>{label}</Badge>
      </div>
      <p className="text-sm font-medium leading-relaxed">{q.prompt}</p>
      {q.type === "mcq" && (
        <ol className="mt-3 grid gap-2 sm:grid-cols-2">
          {q.options.map((o, i) => (
            <li key={i} className={cx("rounded-md border px-3 py-2 text-sm",
              shown && i === q.answer_index ? "border-emerald-500 bg-emerald-50" : "border-line")}>
              <span className="mr-2 font-semibold text-muted">{String.fromCharCode(65 + i)}</span>{o}
            </li>
          ))}
        </ol>
      )}
      <div className="mt-3">
        {shown ? (
          <div className="rounded-md bg-surface-2 px-3 py-2 text-sm">
            <p><span className="font-semibold">Answer:</span> {answerText(q)}</p>
            {q.explanation && <p className="mt-1 text-muted">{q.explanation}</p>}
          </div>
        ) : (
          <Button variant="ghost" className="-ml-2 px-2 py-1 text-xs" onClick={() => setShown(true)}>Show answer</Button>
        )}
      </div>
    </li>
  );
}

export function QuizMaterial({ body }: { body: QuizBody }) {
  return <ol className="space-y-3">{body.questions.map((q, i) => <Question key={i} q={q} n={i + 1} />)}</ol>;
}

export function SlidesMaterial({ body }: { body: SlidesBody }) {
  const [i, setI] = useState(0);
  const slide = body.slides[i];
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-xl font-semibold tracking-tight">{body.deck_title}</h3>
        {body.pdf_url && (
          <a href={body.pdf_url} target="_blank" rel="noreferrer"
            className="inline-flex items-center gap-2 rounded-lg border border-line bg-surface px-3 py-1.5 text-sm font-medium shadow-sm hover:bg-surface-2">
            <svg viewBox="0 0 24 24" className="size-4" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
              <path d="M12 4v11m0 0l-4-4m4 4l4-4M5 20h14" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
            Download PDF
          </a>
        )}
      </div>
      {slide ? (
        <>
          <div className="aspect-[16/9] w-full overflow-y-auto rounded-xl border border-line bg-gradient-to-br from-surface to-surface-2 p-6 sm:p-10">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted">Slide {i + 1} of {body.slides.length}</p>
            <h4 className="mt-2 text-xl font-semibold sm:text-2xl">{slide.title}</h4>
            <ul className="mt-4 list-disc space-y-1.5 pl-5 text-sm sm:text-base">
              {slide.bullets.map((b, j) => <li key={j}>{b}</li>)}
            </ul>
          </div>
          {(slide.explanation || slide.example || slide.question) && (
            <dl className="grid gap-3 text-sm sm:grid-cols-3">
              {slide.explanation && <div><dt className="text-xs font-semibold text-muted">Explanation</dt><dd className="mt-0.5">{slide.explanation}</dd></div>}
              {slide.example && <div><dt className="text-xs font-semibold text-muted">Example</dt><dd className="mt-0.5">{slide.example}</dd></div>}
              {slide.question && <div><dt className="text-xs font-semibold text-muted">Check question</dt><dd className="mt-0.5">{slide.question}{slide.answer && <span className="text-muted"> — {slide.answer}</span>}</dd></div>}
            </dl>
          )}
          <div className="flex items-center justify-between">
            <Button variant="secondary" onClick={() => setI((x) => Math.max(0, x - 1))} disabled={i === 0}>Previous</Button>
            <div className="flex gap-1.5">
              {body.slides.map((_, j) => (
                <button key={j} onClick={() => setI(j)} aria-label={`Slide ${j + 1}`}
                  className={cx("size-2 rounded-full", j === i ? "bg-accent" : "bg-line")} />
              ))}
            </div>
            <Button variant="secondary" onClick={() => setI((x) => Math.min(body.slides.length - 1, x + 1))} disabled={i === body.slides.length - 1}>Next</Button>
          </div>
        </>
      ) : <p className="text-sm text-muted">This deck has no slides.</p>}
    </div>
  );
}

export function VideoMaterial({ body }: { body: VideoBody }) {
  return (
    <div className="space-y-4">
      <h3 className="text-xl font-semibold tracking-tight">{body.title}</h3>
      <video controls preload="metadata" poster={body.poster_url} src={body.video_url} className="w-full rounded-xl border border-line bg-black" />
      <ol className="space-y-2 text-sm">
        {body.scenes.map((s, i) => (
          <li key={i}><span className="font-medium">{s.heading}.</span> <span className="text-muted">{s.narration}</span></li>
        ))}
      </ol>
    </div>
  );
}
