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
    <summary>Recognition confidence over time</summary>
    <p className="meta">A model estimate, not a guarantee that the words are correct.</p>
    <div className="lecture-confidence__chart" aria-label="Recognition confidence by time">
      {bins.map((bin, index) => <button type="button" key={index}
        aria-label={`${timestamp(bin.start)} to ${timestamp(bin.end)}: ${bin.count ? `${Math.round(bin.confidence * 100)}% confidence, ${bin.count} segments` : "no segments"}`}
        aria-pressed={active === index} onClick={() => setActive(index)}>
        <span style={{ height: `${bin.count ? Math.max(8, bin.confidence * 100) : 4}%` }} />
      </button>)}
    </div>
    {selected && <p className="meta" role="status">{timestamp(selected.start)}–{timestamp(selected.end)} · {selected.count} segments
      {selected.count > 0 && ` · ${Math.round(selected.confidence * 100)}% confidence · ${Math.round(selected.teacherShare * 100)}% labelled teacher`}</p>}
  </details>;
}
