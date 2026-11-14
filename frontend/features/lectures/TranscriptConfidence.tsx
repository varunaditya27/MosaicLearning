"use client";

import { useState } from "react";
import { confidenceBins } from "./confidence.mjs";
import type { LectureTranscript } from "@/lib/api/engine";

type Segment = NonNullable<LectureTranscript["original"]>["transcription"]["segments"][number];
const timestamp = (ms: number) => `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")}`;

export function TranscriptConfidence({ segments }: { segments: Segment[] }) {
  const [active, setActive] = useState<number | null>(null);
  const bins = confidenceBins(segments);
  if (!bins.length) return null;
  const selected = active === null ? null : bins[active];
  return <details className="lecture-confidence">
    <summary>How sure the computer was, over time</summary>
    <p className="meta">This is the computer&rsquo;s own guess. Some words may still be wrong, so read the text before you use it.</p>
    <div className="lecture-confidence__chart" aria-label="How sure the computer was, over time">
      {bins.map((bin, index) => <button type="button" key={index}
        aria-label={`${timestamp(bin.start)} to ${timestamp(bin.end)}: ${bin.count ? `${Math.round(bin.confidence * 100)}% sure, ${bin.count} parts` : "nothing said"}`}
        aria-pressed={active === index} onClick={() => setActive(index)}>
        <span style={{ height: `${bin.count ? Math.max(8, bin.confidence * 100) : 4}%` }} />
      </button>)}
    </div>
    {selected && <p className="meta" role="status">{timestamp(selected.start)}–{timestamp(selected.end)} · {selected.count} {selected.count === 1 ? "part" : "parts"}
      {selected.count > 0 && ` · ${Math.round(selected.confidence * 100)}% sure · ${Math.round(selected.teacherShare * 100)}% of it from the teacher`}</p>}
  </details>;
}
