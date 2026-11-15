import Image from "next/image";

const WHO = [
  { name: "Teachers", promise: "Prepare in minutes.", kind: "present", src: "/landing/product/screen-teacher.jpg",
    alt: "A teacher's review queue: a list of notes, quizzes and slides waiting for approval, each with a Review button",
    items: ["Notes and slides, with a printable PDF.", "A quiz with answers and reasons.", "Read each one, ask for changes, then share with a class."] },
  { name: "Students", promise: "Revise your way.", kind: "read", src: "/landing/product/screen-student.jpg",
    alt: "A student's quiz after checking: the right answers marked in green, each with a one-line reason",
    items: ["Quizzes that mark your answers and say why.", "Slides with check-yourself questions.", "Notes in Hindi, Kannada, Telugu or Tamil."] },
] as const;

export function Audiences() {
  return (
    <section className="lp-who" aria-labelledby="who-title">
      <div className="container">
        <h2 id="who-title" className="visually-hidden">For teachers and for students</h2>
        {WHO.map((w, i) => (
          <article key={w.name} className={`lp-role kind-${w.kind}${i % 2 ? " lp-role--flip" : ""}`}>
            <div className="lp-role__copy" data-reveal>
              <p className="lp-role__name lp-title">{w.name}</p>
              <h3>{w.promise}</h3>
              <ul>{w.items.map((item) => <li key={item}>{item}</li>)}</ul>
            </div>
            <figure className="lp-role__shot" data-reveal style={{ "--i": 1 } as React.CSSProperties}>
              <Image src={w.src} alt={w.alt} width={1052} height={690} unoptimized loading="lazy" />
            </figure>
          </article>
        ))}
      </div>
    </section>
  );
}
