import Image from "next/image";

export function Trust() {
  return (
    <section className="lp-trust" aria-labelledby="trust-title">
      <div className="container lp-trust__grid">
        <div className="lp-trust__copy" data-reveal>
          <h2 id="trust-title" className="lp-title">Checked before you see it</h2>
          <p className="lp-lead">
            A second pass scores every draft. One that falls short is rewritten, and if it still does, you see a warning.
          </p>
          <p className="lp-hand">Every page says it: AI-generated, not teacher-reviewed.</p>
        </div>
        <figure className="lp-review" data-reveal style={{ "--i": 1 } as React.CSSProperties}>
          <Image src="/landing/product/review.jpg" alt="The automatic check on a set of notes: passed, one note about completeness, and six scores" width={760} height={463} unoptimized loading="lazy" />
        </figure>
      </div>
    </section>
  );
}
