import Image from "next/image";

export function Trust() {
  return (
    <section className="lp-trust" aria-labelledby="trust-title">
      <div className="container lp-trust__grid">
        <div className="lp-trust__copy" data-reveal>
          <h2 id="trust-title" className="lp-title">Checked before you see it</h2>
          <p className="lp-lead">
            A second look scores every draft. If one falls short, it is rewritten. If it still falls short, you see a warning.
          </p>
          <p className="lp-hand">Every page says so: made by AI, not yet checked by a teacher.</p>
        </div>
        <figure className="lp-review" data-reveal style={{ "--i": 1 } as React.CSSProperties}>
          <Image src="/landing/product/review.jpg" alt="The quick check on a set of notes: passed, with one note that the homework task is missing, and six scores" width={600} height={489} unoptimized loading="lazy" />
        </figure>
      </div>
    </section>
  );
}
