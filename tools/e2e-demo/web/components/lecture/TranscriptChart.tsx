"use client";

import { useMemo, useState } from "react";
import type { Segment } from "@/lib/api";
import { timestamp } from "@/lib/format";
import { cx } from "../ui";

interface Bin { start: number; end: number; confidence: number; count: number; teacherShare: number }

/** Splits the lecture into equal time slices and averages segment confidence in each. */
function bins(segments: Segment[], target = 12): Bin[] {
  if (segments.length === 0) return [];
  // Short lectures: one bar per segment reads better than mostly-empty time slices.
  if (segments.length <= target) {
    return segments.map((s) => ({ start: s.start_time_ms, end: s.end_time_ms, confidence: s.confidence, count: 1,
      teacherShare: s.speaker === "teacher" ? 1 : 0 }));
  }
  const end = Math.max(...segments.map((s) => s.end_time_ms));
  const n = Math.min(target, segments.length);
  const width = end / n;
  return Array.from({ length: n }, (_, i) => {
    const lo = i * width;
    const hi = (i + 1) * width;
    const inBin = segments.filter((s) => s.start_time_ms >= lo && (s.start_time_ms < hi || (i === n - 1 && s.start_time_ms <= hi)));
    const weight = inBin.reduce((a, s) => a + Math.max(1, s.end_time_ms - s.start_time_ms), 0);
    const confidence = weight ? inBin.reduce((a, s) => a + s.confidence * Math.max(1, s.end_time_ms - s.start_time_ms), 0) / weight : 0;
    const teacher = inBin.filter((s) => s.speaker === "teacher").length;
    return { start: lo, end: hi, confidence, count: inBin.length, teacherShare: inBin.length ? teacher / inBin.length : 0 };
  });
}

export function TranscriptChart({ segments }: { segments: Segment[] }) {
  const data = useMemo(() => bins(segments), [segments]);
  const lowest = data.reduce((best, b, i) => (b.count && (best < 0 || b.confidence < data[best].confidence) ? i : best), -1);
  const [hover, setHover] = useState<number | null>(null);
  const active = hover ?? lowest;

  if (data.length === 0) {
    return <div className="grid h-[220px] place-items-center text-sm text-muted">The chart appears once the transcript is ready.</div>;
  }

  const H = 170;
  return (
    <div className="relative">
      <div className="flex gap-3">
        <div className="flex h-[170px] flex-col justify-between pb-0 text-right text-xs text-muted" aria-hidden>
          <span>100</span><span>75</span><span>50</span><span>25</span><span>0</span>
        </div>
        <div className="relative flex-1">
          <div className="flex h-[170px] items-end justify-between gap-1" role="list" aria-label="Recognition confidence across the lecture">
            {data.map((b, i) => {
              const h = b.count ? Math.max(14, b.confidence * H) : 10;
              const on = i === active;
              return (
                <button key={i} role="listitem" type="button"
                  onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)} onFocus={() => setHover(i)} onBlur={() => setHover(null)}
                  aria-label={`${timestamp(b.start)} to ${timestamp(b.end)}: ${Math.round(b.confidence * 100)}% confidence, ${b.count} segments`}
                  className="group relative flex h-full flex-1 items-end justify-center outline-none">
                  <span className={cx("relative w-full max-w-[22px] rounded-full transition-colors",
                    !b.count ? "bg-[#eef1f5]" : on ? "bg-data" : "bg-data-soft group-hover:bg-data/70")}
                    style={{ height: h }}>
                    {on && b.count > 0 && <span className="absolute -top-1 left-1/2 size-3.5 -translate-x-1/2 rounded-full border-[3px] border-white bg-data shadow" />}
                  </span>
                </button>
              );
            })}
          </div>
          {active >= 0 && data[active] && (
            <div className="pointer-events-none absolute z-10 w-[170px] rounded-xl bg-[#111827] px-3 py-2.5 text-xs text-white shadow-xl"
              style={{ left: `clamp(0px, calc(${((active + 0.5) / data.length) * 100}% - 85px), calc(100% - 170px))`, top: -8 }}>
              <div className="flex justify-between py-0.5"><span className="text-white/60">Time</span><span>{timestamp(data[active].start)}–{timestamp(data[active].end)}</span></div>
              <div className="flex justify-between py-0.5"><span className="text-white/60">Confidence</span><span>{Math.round(data[active].confidence * 100)}%</span></div>
              <div className="flex justify-between py-0.5"><span className="text-white/60">Segments</span><span>{data[active].count}</span></div>
              <div className="flex justify-between py-0.5"><span className="text-white/60">Teacher</span><span>{Math.round(data[active].teacherShare * 100)}%</span></div>
            </div>
          )}
          <div className="mt-3 flex justify-between gap-1 text-[11px] text-muted" aria-hidden>
            {data.map((b, i) => <span key={i} className="flex-1 text-center tabular-nums">{timestamp(b.start)}</span>)}
          </div>
        </div>
      </div>
    </div>
  );
}
