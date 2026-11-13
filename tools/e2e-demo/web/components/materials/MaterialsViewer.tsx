"use client";

import { useState } from "react";
import type { Criterion, Material } from "@/lib/api";
import { CRITERIA, FORMAT_LABEL, LANGUAGE_LABEL } from "@/lib/format";
import { Alert, Badge, Card, cx } from "../ui";
import { QuizMaterial, SlidesMaterial, TextMaterial, VideoMaterial } from "./MaterialBodies";

function Body({ m }: { m: Material }) {
  switch (m.format) {
    case "notes":
    case "explanation":
      return <TextMaterial body={m.body} />;
    case "quiz":
      return <QuizMaterial body={m.body} />;
    case "slides":
      return <SlidesMaterial body={m.body} />;
    default:
      return <VideoMaterial body={m.body} />;
  }
}

function ReviewPanel({ m }: { m: Material }) {
  const r = m.review;
  return (
    <aside className="space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold">AI review</h3>
        <Badge tone={r.passed ? "green" : "amber"} dot>{r.passed ? "Passed" : "Not passed"}</Badge>
      </div>
      <ul className="space-y-2.5">
        {(Object.keys(CRITERIA) as Criterion[]).map((c) => {
          const v = r.scores[c] ?? 0;
          return (
            <li key={c}>
              <div className="flex justify-between text-xs">
                <span className="text-muted">{CRITERIA[c]}</span>
                <span className="font-medium tabular-nums">{Math.round(v * 100)}</span>
              </div>
              <div className="mt-1 h-1.5 rounded-full bg-surface-2">
                <div className={cx("h-full rounded-full", v >= 0.6 ? "bg-emerald-500" : "bg-amber-500")} style={{ width: `${v * 100}%` }} />
              </div>
            </li>
          );
        })}
      </ul>
      <dl className="grid grid-cols-2 gap-2 border-t border-line pt-3 text-xs">
        <dt className="text-muted">Attempts</dt><dd className="text-right font-medium">{r.attempts}</dd>
        <dt className="text-muted">Language</dt><dd className="text-right font-medium">{LANGUAGE_LABEL[m.output_language]}</dd>
        <dt className="text-muted">Grounded</dt><dd className="text-right font-medium">{m.grounded ? "Yes" : "No"}</dd>
      </dl>
      {r.issues.length > 0 && (
        <div className="border-t border-line pt-3">
          <p className="mb-1.5 text-xs font-semibold text-muted">Reviewer notes</p>
          <ul className="space-y-1.5 text-xs">
            {r.issues.map((i, k) => <li key={k}><span className="font-medium">{CRITERIA[i.criterion]}:</span> {i.message}</li>)}
          </ul>
        </div>
      )}
    </aside>
  );
}

export function MaterialsViewer({ materials, initial = 0 }: { materials: Material[]; initial?: number }) {
  const [active, setActive] = useState(initial);
  const m = materials[Math.min(active, materials.length - 1)];
  if (!m) return null;
  return (
    <Card>
      <div className="flex gap-1 overflow-x-auto border-b border-line px-4 pt-2" role="tablist">
        {materials.map((x, i) => (
          <button key={x.format} role="tab" aria-selected={i === active} onClick={() => setActive(i)}
            className={cx("-mb-px flex items-center gap-2 whitespace-nowrap border-b-2 px-3 py-3 text-sm font-medium transition",
              i === active ? "border-accent text-ink" : "border-transparent text-muted hover:text-ink")}>
            {FORMAT_LABEL[x.format]}
            {!x.review.passed && <span className="size-1.5 rounded-full bg-amber-500" aria-label="review not passed" />}
          </button>
        ))}
      </div>
      <div className="grid gap-6 p-5 lg:grid-cols-[1fr_260px]">
        <div className="min-w-0 space-y-4">
          {!m.review.passed && (
            <Alert title="AI review did not pass">
              The automatic check flagged this material after {m.review.attempts} attempts. Read it carefully before using it in class.
            </Alert>
          )}
          {!m.grounded && (
            <p className="text-xs text-muted">
              Not curriculum-grounded: written from the transcript alone, with no textbook references. AI-generated, not teacher-reviewed.
            </p>
          )}
          <Body m={m} />
        </div>
        <div className="lg:border-l lg:border-line lg:pl-6"><ReviewPanel m={m} /></div>
      </div>
    </Card>
  );
}
