"use client";

import { useEffect, useRef, useState } from "react";

/** A loop cut from real narrated lessons, with Mira beside the drawing. It starts silent; sound is the visitor's choice. It never starts if they prefer less motion. */
export function Reel() {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(true);
  const [muted, setMuted] = useState(true);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) video.current?.pause();
  }, []);

  function toggleSound() {
    const el = video.current;
    if (!el) return;
    el.muted = !el.muted;
    setMuted(el.muted);
    if (!el.muted && el.paused) void el.play();
  }

  function toggle() {
    const el = video.current;
    if (!el) return;
    if (el.paused) void el.play();
    else el.pause();
  }

  return (
    <section id="reel" className="lp-reel lp-fill" aria-labelledby="reel-title">
      <div className="container">
        <div className="lp-reel__head" data-reveal>
          <h2 id="reel-title" className="lp-title">Videos that draw the idea</h2>
          <p className="lp-lead">A narrator explains it, the screen draws it one part at a time, and Mira stands beside it.</p>
        </div>
        <div className="lp-reel__frame" data-reveal>
          <video
            ref={video}
            muted
            loop
            playsInline
            autoPlay
            preload="metadata"
            poster="/landing/reel-poster.jpg"
            aria-label="Clips from a narrated lesson: a plant cell, a chemical equation, Newton's laws of motion and a chart about light, with Mira beside each drawing"
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
          >
            <source src="/landing/reel.mp4" type="video/mp4" />
          </video>
          <button type="button" className="btn btn--secondary btn--small lp-reel__toggle" onClick={toggle}>
            {playing ? "Pause" : "Play"}
          </button>
          <button type="button" className="btn btn--secondary btn--small lp-reel__sound" aria-pressed={!muted} onClick={toggleSound}>
            {muted ? "Sound on" : "Sound off"}
          </button>
        </div>
      </div>
    </section>
  );
}
