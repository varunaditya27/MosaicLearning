"use client";

import { useRef } from "react";
import { Glyph, glyphOf } from "@/components/brand/Glyph";
import type { Format, Material } from "@/lib/api/engine";
import { KIND, LABEL } from "@/lib/copy";

const count = (n: number, one: string, many: string) => `${n} ${n === 1 ? one : many}`;

function fact(m: Material): string {
  switch (m.format) {
    case "explanation":
    case "notes": return count(m.body.sections.length, "section", "sections");
    case "quiz": return count(m.body.questions.length, "question", "questions");
    case "slides": return count(m.body.slides.length, "slide", "slides");
    default: return `${Math.round(m.body.duration_seconds)} seconds, ${m.format === "narrated_video" ? "with a voice" : "no sound"}`;
  }
}

const isVideo = (f: Format) => f === "animation" || f === "narrated_video";

/** The mosaic: one tile per output. Tiles are tabs for the reader below. */
export function Board({ materials, selected, onSelect }: { materials: Material[]; selected: Format; onSelect: (f: Format) => void }) {
  const refs = useRef<Record<string, HTMLButtonElement | null>>({});

  function key(event: React.KeyboardEvent, index: number) {
    const last = materials.length - 1;
    let next: number;
    switch (event.key) {
      case "ArrowRight": next = index === last ? 0 : index + 1; break;
      case "ArrowLeft": next = index === 0 ? last : index - 1; break;
      case "Home": next = 0; break;
      case "End": next = last; break;
      default: return;
    }
    event.preventDefault();
    const f = materials[next].format;
    onSelect(f);
    refs.current[f]?.focus();
  }

  return (
    <div className="board" role="tablist" aria-label="Your materials">
      {materials.map((m, i) => (
        <button
          key={m.format}
          ref={(el) => { refs.current[m.format] = el; }}
          id={`tab-${m.format}`}
          type="button"
          role="tab"
          aria-selected={m.format === selected}
          aria-controls="reader"
          tabIndex={m.format === selected ? 0 : -1}
          className={`tile kind-${KIND[m.format]}${isVideo(m.format) ? " tile--wide" : ""}`}
          onClick={() => onSelect(m.format)}
          onKeyDown={(e) => key(e, i)}
        >
          <span className="tile-head"><Glyph name={glyphOf(m.format)} /><span className="tile-name">{LABEL[m.format]}</span></span>
          <span className="tile-fact">{fact(m)}</span>
          {!m.review.passed && <span className="tile-review is-flagged">Read carefully</span>}
        </button>
      ))}
    </div>
  );
}

export function GhostBoard({ formats }: { formats: Format[] }) {
  return (
    <div className="board board--ghost" aria-hidden="true">
      {formats.map((f) => (
        <div key={f} className={`tile kind-${KIND[f]}${isVideo(f) ? " tile--wide" : ""}`}>
          <span className="tile-head"><Glyph name={glyphOf(f)} /><span className="tile-name">{LABEL[f]}</span></span>
        </div>
      ))}
    </div>
  );
}
