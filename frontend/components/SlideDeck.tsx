"use client";

import { useRef, useState } from "react";
import type { Slide } from "@/lib/api";

export function SlideDeck({ slides }: { slides: Slide[] }) {
  const [index, setIndex] = useState(0);
  const card = useRef<HTMLDivElement>(null);
  const slide = slides[index];
  const go = (to: number) => {
    setIndex(Math.min(slides.length - 1, Math.max(0, to)));
    // Keep the whole slide on screen after a change (nothing moves if it already is).
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    card.current?.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
  };

  function key(event: React.KeyboardEvent) {
    if (event.key === "ArrowRight") go(index + 1);
    else if (event.key === "ArrowLeft") go(index - 1);
    else return;
    event.preventDefault();
  }

  const boxes = [
    slide.explanation && (
      <div key="plain" className="slide-box slide-box--plain">
        <span className="slide-label">In plain words</span>
        {slide.explanation}
      </div>
    ),
    slide.example && (
      <div key="example" className="slide-box slide-box--example">
        <span className="slide-label">Example</span>
        {slide.example}
      </div>
    ),
    slide.question && (
      <div key="check" className="slide-box slide-box--check">
        <span className="slide-label">Check yourself</span>
        {slide.question}
        <details key={index}>
          <summary>Show answer</summary>
          <p className="slide-answer">{slide.answer}</p>
        </details>
      </div>
    ),
  ].filter(Boolean);
  const points = slide.bullets.length > 0 && (
    <ul className="slide-points">{slide.bullets.map((b, i) => <li key={i}>{b}</li>)}</ul>
  );
  const columns = points ? [points, boxes] : [boxes.slice(0, 1), boxes.slice(1)];

  return (
    <div className="deck kind-present" role="region" aria-label="Slides" tabIndex={0} onKeyDown={key}>
      <div className="deck-card" aria-live="polite" ref={card}>
        <div className="deck-inner">
          <h3 className="slide-title">{slide.title}</h3>
          <div className="slide-grid">
            {columns.filter((c) => (Array.isArray(c) ? c.length > 0 : true)).map((c, i) => (
              <div key={i} className="slide-col">{c}</div>
            ))}
          </div>
          <span className="slide-count num">{index + 1} / {slides.length}</span>
        </div>
      </div>
      <div className="deck-nav">
        <button type="button" className="btn btn--secondary" disabled={index === 0} onClick={() => go(index - 1)}>Previous</button>
        <div className="deck-progress">
          {slides.map((s, i) => (
            <button
              key={i}
              type="button"
              className={`deck-dot${i === index ? " is-current" : ""}`}
              aria-label={`Slide ${i + 1} of ${slides.length}: ${s.title}`}
              aria-current={i === index ? "true" : undefined}
              onClick={() => go(i)}
            />
          ))}
        </div>
        <button type="button" className="btn btn--kind" disabled={index === slides.length - 1} onClick={() => go(index + 1)}>Next</button>
      </div>
    </div>
  );
}
