"use client";

import { Glyph } from "@/components/brand/Glyph";
import { useEffect, useRef, useState } from "react";
import { Button } from "@/components/ui/Button";
import type { Language, Slide } from "@/lib/api/engine";
import { SLIDE_LABELS, SlideLabelsContext } from "./slideLabels";
import { SlideView } from "./SlideLayouts";

export function SlideDeck({ slides, language = "en" }: { slides: Slide[]; language?: Language }) {
  const t = SLIDE_LABELS[language] ?? SLIDE_LABELS.en;
  const [index, setIndex] = useState(0);
  const card = useRef<HTMLDivElement>(null);
  const deck = useRef<HTMLDivElement>(null);
  const [full, setFull] = useState(false);
  const slide = slides[index];
  const go = (to: number) => {
    setIndex(Math.min(slides.length - 1, Math.max(0, to)));
    // Keep the whole slide on screen after a change (nothing moves if it already is).
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    card.current?.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
  };

  useEffect(() => {
    const sync = () => setFull(document.fullscreenElement === deck.current);
    document.addEventListener("fullscreenchange", sync);
    return () => document.removeEventListener("fullscreenchange", sync);
  }, []);

  function toggleFull() {
    if (document.fullscreenElement) void document.exitFullscreen();
    else void deck.current?.requestFullscreen();
  }

  function key(event: React.KeyboardEvent) {
    if (event.key === "ArrowRight") go(index + 1);
    else if (event.key === "ArrowLeft") go(index - 1);
    else return;
    event.preventDefault();
  }

  const boxes = [
    slide.explanation && (
      <div key="plain" className="slide-box slide-box--plain">
        <span className="slide-label">{t.plain}</span>
        {slide.explanation}
      </div>
    ),
    slide.example && (
      <div key="example" className="slide-box slide-box--example">
        <span className="slide-label">{t.example}</span>
        {slide.example}
      </div>
    ),
    slide.question && (
      <div key="check" className="slide-box slide-box--check">
        <span className="slide-label">{t.check}</span>
        {slide.question}
        <details key={index}>
          <summary>{t.show}</summary>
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
    <SlideLabelsContext.Provider value={t}>
    <div className="deck kind-present" role="region" aria-label="Slides" tabIndex={0} onKeyDown={key} ref={deck}>
      <div className="deck-card" aria-live="polite" ref={card}>
        <div className="deck-inner">
          {slide.layout ? <SlideView slide={slide} index={index} total={slides.length} /> : (
            <>
              <h3 className="slide-title">{slide.title}</h3>
              <div className="slide-grid">
                {columns.filter((c) => (Array.isArray(c) ? c.length > 0 : true)).map((c, i) => (
                  <div key={i} className="slide-col">{c}</div>
                ))}
              </div>
            </>
          )}
          <span className="slide-count num">{index + 1} / {slides.length}</span>
        </div>
      </div>
      <div className="deck-nav">
        <Button disabled={index === 0} onClick={() => go(index - 1)}><Glyph name="arrow" className="glyph--flip" />Previous</Button>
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
        <Button variant="kind" disabled={index === slides.length - 1} onClick={() => go(index + 1)}>Next<Glyph name="arrow" /></Button>
        <Button small onClick={toggleFull} aria-pressed={full}>{full ? "Exit full screen" : "Full screen"}</Button>
      </div>
      <ol className="deck-print">
        {slides.map((s, i) => (
          <li key={i}>
            <h3>{s.title}</h3>
            {s.bullets.length > 0 && <ul>{s.bullets.map((b, j) => <li key={j}>{b}</li>)}</ul>}
            {s.explanation && <p>{s.explanation}</p>}
            {s.example && <p><strong>{t.example}:</strong> {s.example}</p>}
            {s.question && <p><strong>{t.check}:</strong> {s.question} <em>{s.answer}</em></p>}
          </li>
        ))}
      </ol>
    </div>
    </SlideLabelsContext.Provider>
  );
}
