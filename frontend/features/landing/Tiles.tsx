"use client";

import Image from "next/image";
import { useState } from "react";
import { Glyph } from "@/components/brand/Glyph";
import type { Sample } from "./samples";

/** The four kinds of material as small, readable faces. They show real engine output; see samples.ts. */
export function NotesTile({ notes, compact = false, limit }: { notes: Sample["notes"]; compact?: boolean; limit?: number }) {
  return (
    <article className="tile kind-read" aria-label="Notes">
      <h3 className="tile__label">Notes</h3>
      <div className="tile__body tile__sheet">
        <p className="tile__title">{notes.title}</p>
        <ul>
          {notes.points.slice(0, limit ?? (compact ? 3 : undefined)).map((p) => <li key={p.heading}><strong>{/[.?!]$/.test(p.heading) ? p.heading : `${p.heading}.`}</strong> {p.line}</li>)}
        </ul>
      </div>
    </article>
  );
}

/** A real question. Pick an answer to see it marked and explained. Remount with a new `key` to reset it. */
export function QuizTile({ quiz }: { quiz: Sample["quiz"] }) {
  const [picked, setPicked] = useState<number | null>(null);
  const done = picked !== null;
  return (
    <article className="tile kind-practice" aria-label="Quiz">
      <h3 className="tile__label">Quiz</h3>
      <div className="tile__body tile__sheet">
        <p className="tile__title">{quiz.prompt}</p>
        <div className="tile-options">
          {quiz.options.map((option, i) => {
            const state = !done ? "" : i === quiz.answer ? " is-correct" : i === picked ? " is-wrong" : "";
            return (
              <button key={option} type="button" className={`tile-option${state}`} disabled={done} onClick={() => setPicked(i)}>
                <span className="tile-option__letter" aria-hidden="true">{String.fromCharCode(65 + i)}</span>
                <span>{option}</span>
                {state === " is-correct" && <span className="tile-option__mark"><Glyph name="check" /><span className="visually-hidden">Correct answer</span></span>}
                {state === " is-wrong" && <span className="tile-option__mark"><Glyph name="cross" /><span className="visually-hidden">Your answer</span></span>}
              </button>
            );
          })}
        </div>
        <p className="tile__why" role="status">{done ? quiz.why : "Pick an answer."}</p>
      </div>
    </article>
  );
}

export function SlideTile({ slide, compact = false }: { slide: Sample["slide"]; compact?: boolean }) {
  return (
    <article className="tile kind-present" aria-label="Slides">
      <h3 className="tile__label">Slides</h3>
      <div className="tile__body tile__sheet">
        <p className="tile__title">{slide.title}</p>
        <ul>{slide.bullets.map((b) => <li key={b}>{b}</li>)}</ul>
        {!compact && <p className="tile__aside"><strong>In plain words.</strong> {slide.explanation}</p>}
      </div>
    </article>
  );
}

export function VideoTile({ scene, compact = false }: { scene: Sample["scene"]; compact?: boolean }) {
  return (
    <article className="tile kind-watch" aria-label="Video">
      <h3 className="tile__label">Video</h3>
      <div className="tile__body tile__scene">
        <Image src={scene.src} alt={scene.alt} width={1280} height={720} unoptimized />
        {!compact && <p className="tile__caption">{scene.caption}, drawn one part at a time with a narrator.</p>}
      </div>
    </article>
  );
}
