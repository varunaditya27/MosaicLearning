import Image from "next/image";

const SUBJECTS = [
  { name: "Biology", line: "Cells and gene crosses.", src: "/landing/scenes/cell.jpg", alt: "An animal cell with its membrane, nucleus and mitochondria labelled" },
  { name: "Chemistry", line: "Reactions, atoms and molecules.", src: "/landing/scenes/reaction.jpg", alt: "A balanced equation for burning hydrogen, with each substance named" },
  { name: "Physics", line: "Circuits, waves and light rays.", src: "/landing/scenes/circuit.jpg", alt: "A simple circuit with a battery and a bulb, current flowing around it" },
  { name: "Maths", line: "Graphs, solids and probability trees.", src: "/landing/scenes/graph.jpg", alt: "A parabola with two marked points and their coordinates" },
];
export function Subjects() {
  return (
    <section className="lp-subjects" aria-labelledby="subjects-title">
      <div className="container">
        <div className="lp-subjects__head" data-reveal>
          <h2 id="subjects-title" className="lp-title">Pictures made for each subject</h2>
          <p className="lp-lead">27 kinds of pictures, each made from a ready-made design so it comes out clean every time.</p>
        </div>
        <div className="lp-subjects__grid">
          {SUBJECTS.map((s, i) => (
            <figure key={s.name} className="lp-subject" data-reveal style={{ "--i": i } as React.CSSProperties}>
              <div className="lp-shot"><Image src={s.src} alt={s.alt} width={1280} height={720} unoptimized loading="lazy" /></div>
              <figcaption><h3>{s.name}</h3><p>{s.line}</p></figcaption>
            </figure>
          ))}
        </div>
      </div>
    </section>
  );
}
