import Link from "next/link";
import { Mosaic } from "./Mosaic";

export function Hero() {
  return (
    <section className="lp-hero" aria-labelledby="hero-title">
      <div className="container lp-hero__grid">
        <div className="lp-hero__copy">
          <h1 id="hero-title" className="lp-display">One lecture, four ways to learn.</h1>
          <p className="lp-lead">Notes, a quiz, slides and a narrated video from one transcript.</p>
          <div className="actions">
            <Link className="btn btn--primary btn--large" href="/studio">Try it now</Link>
            <a className="btn btn--secondary btn--large" href="#reel">Watch the reel</a>
          </div>
        </div>
        <div className="lp-hero__art">
          <Mosaic />
          <p className="lp-hand lp-hero__note">See how it all fits together.</p>
        </div>
      </div>
    </section>
  );
}
