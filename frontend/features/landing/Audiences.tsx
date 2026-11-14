const WHO = [
  { name: "Teachers", promise: "Prepare in minutes.",
    items: ["Notes and slides, with a printable PDF.", "A quiz with answers and reasons.", "A video to pause and discuss."] },
  { name: "Students", promise: "Revise your way.",
    items: ["Slides with check-yourself questions.", "A narrated video to rewatch.", "Text in Hindi, Kannada, Telugu or Tamil."] },
];

export function Audiences() {
  return (
    <section className="lp-who" aria-labelledby="who-title">
      <div className="container">
        <h2 id="who-title" className="visually-hidden">For teachers and for students</h2>
        <div className="lp-who__grid">
          {WHO.map((w, i) => (
            <article key={w.name} className="lp-panel" data-reveal style={{ "--i": i } as React.CSSProperties}>
              <p className="lp-panel__name lp-title">{w.name}</p>
              <h3>{w.promise}</h3>
              <ul>{w.items.map((item) => <li key={item}>{item}</li>)}</ul>
            </article>
          ))}
        </div>
        <p className="lp-who__note meta" data-reveal>Videos are in English for now.</p>
      </div>
    </section>
  );
}
