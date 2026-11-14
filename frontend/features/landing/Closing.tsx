import Link from "next/link";
import { Ribbon } from "@/components/brand/Ribbon";

export function Closing() {
  return (
    <section className="lp-close" aria-labelledby="close-title">
      <Ribbon />
      <div className="container lp-close__inner" data-reveal>
        <h2 id="close-title" className="lp-display">Bring your next lecture.</h2>
        <Link className="btn btn--paper btn--large" href="/studio">Try it now</Link>
      </div>
    </section>
  );
}
