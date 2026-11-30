import Link from "next/link";
import { ProtectedLink } from "@/components/ui/ProtectedLink";
import { Ribbon } from "@/components/brand/Ribbon";

export function Closing() {
  return (
    <section className="lp-close lp-fill" aria-labelledby="close-title">
      <Ribbon />
      <div className="container lp-close__inner" data-reveal>
        <h2 id="close-title" className="lp-display">Bring your next lecture.</h2>
        <div className="actions">
          <ProtectedLink className="btn btn--paper btn--large" href="/studio">Try it now</ProtectedLink>
          <Link className="btn btn--ghost-light btn--large" href="/login">Sign in</Link>
        </div>
      </div>
    </section>
  );
}
