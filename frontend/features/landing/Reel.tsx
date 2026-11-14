"use client";

import { useEffect, useRef, useState } from "react";

/** A silent loop cut from real explainer videos. It stops on request, and never starts if the visitor prefers less motion. */
export function Reel() {
  const video = useRef<HTMLVideoElement>(null);
  const [playing, setPlaying] = useState(true);

  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) video.current?.pause();
  }, []);

  function toggle() {
    const el = video.current;
    if (!el) return;
    if (el.paused) void el.play();
    else el.pause();
  }

  return (
    <section id="reel" className="lp-reel" aria-labelledby="reel-title">
      <div className="container">
        <div className="lp-reel__head" data-reveal>
          <h2 id="reel-title" className="lp-title">Videos that draw the idea</h2>
          <p className="lp-lead">The narrator says it, the screen draws it, one part at a time.</p>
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
            aria-label="Clips from explainer videos: a chemical reaction, a cell, a carbon atom, an electric circuit, a wave and a gene cross"
            onPlay={() => setPlaying(true)}
            onPause={() => setPlaying(false)}
          >
            <source src="/landing/reel.mp4" type="video/mp4" />
          </video>
          <button type="button" className="btn btn--secondary btn--small lp-reel__toggle" onClick={toggle}>
            {playing ? "Pause" : "Play"}
          </button>
        </div>
      </div>
    </section>
  );
}
