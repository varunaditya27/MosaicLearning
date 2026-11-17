import Image from "next/image";
import { Logo } from "@/components/brand/Logo";
import type { Slide, SlideVisual } from "@/lib/api/engine";

/** Icon names are the engine's own file names; anything else is never put in a path. */
const ICON = /^[a-z0-9-]+$/;
const KINDS = ["read", "practice", "watch", "present"] as const;
const kindOf = (i: number) => `kind-${KINDS[i % 4]}`;

/** The hub and parts of a diagram sit on an ellipse, placed in a 1120 by 330 box exactly as the PDF places them. */
function ring(count: number) {
  const [width, height, cx, cy, rx, ry] = [1120, 330, 560, 150, 410, 118];
  return Array.from({ length: count }, (_, i) => {
    const angle = Math.PI / 2 - (i * 2 * Math.PI) / count;
    return { x: cx + rx * Math.cos(angle), y: cy - ry * Math.sin(angle), width, height, cx, cy };
  });
}

function Take({ children }: { children?: string }) {
  return children ? <p className="sl-take">{children}</p> : null;
}

/** One slide drawn from its layout. Decks made before layouts existed have none and are drawn by the caller from the text fields. */
export function SlideView({ slide, index, total }: { slide: Slide; index: number; total: number }) {
  const v: SlideVisual = slide.visual ?? {};
  if (slide.layout === "claim") {
    const label = index === 0 ? "Today's question" : index === total - 1 ? "You can now" : null;
    return (
      <div className="sl-claim">
        <div className={v.icon && ICON.test(v.icon) && v.icon !== "none" ? "sl-tile" : "sl-mark"} aria-hidden="true">
          {v.icon && ICON.test(v.icon) && v.icon !== "none" ? <Image src={`/slide-icons/${v.icon}.svg`} alt="" width={96} height={96} unoptimized /> : <Logo />}
        </div>
        <div>
          {label && <span className="sl-eyebrow">{label}</span>}
          <h3 className="sl-claim__title">{slide.title}</h3>
          <p className="sl-claim__line">{v.line}</p>
        </div>
      </div>
    );
  }
  if (slide.layout === "check") {
    return (
      <div className="sl-check">
        <div className="sl-q" aria-hidden="true">?</div>
        <div className="sl-check__body">
          <span className="sl-eyebrow">Check yourself</span>
          <p className="sl-check__question">{slide.question}</p>
          <details key={slide.title}>
            <summary>Show answer</summary>
            <p className="sl-check__answer">{slide.answer}</p>
          </details>
        </div>
      </div>
    );
  }
  const title = <h3 className="slide-title">{slide.title}</h3>;
  if (slide.layout === "flow") {
    return (
      <>
        {title}
        <ol className="sl-flow">
          {(v.steps ?? []).map((step, i) => (
            <li key={i} className={kindOf(i)}><span className="sl-no">{i + 1}</span>{step}</li>
          ))}
        </ol>
        <Take>{v.takeaway}</Take>
      </>
    );
  }
  if (slide.layout === "compare") {
    const side = (name: string, items: string[] | undefined, kind: string) => (
      <div className={`sl-side ${kind}`}>
        <h4>{name}</h4>
        <ul>{(items ?? []).map((x, i) => <li key={i}>{x}</li>)}</ul>
      </div>
    );
    return (
      <>
        {title}
        <div className="sl-compare">{side(v.left_title ?? "", v.left_items, "kind-read")}{side(v.right_title ?? "", v.right_items, "kind-present")}</div>
        <Take>{v.takeaway}</Take>
      </>
    );
  }
  if (slide.layout === "formula") {
    return (
      <>
        {title}
        <div className="sl-formula">
          <p className="sl-formula__big">{v.formula}</p>
          <dl className="sl-legend">
            {(v.legend ?? []).map((x, i) => <div key={i}><dt>{x.symbol}</dt><dd>{x.meaning}</dd></div>)}
          </dl>
        </div>
        <Take>{v.takeaway}</Take>
      </>
    );
  }
  if (slide.layout === "example") {
    return (
      <>
        {title}
        <div className="sl-example">
          <div className="sl-col kind-read"><h4>Given</h4><ul>{(v.given ?? []).map((x, i) => <li key={i}>{x}</li>)}</ul></div>
          <div className="sl-col sl-col--steps"><h4>Working</h4><ol>{(v.steps ?? []).map((x, i) => <li key={i}>{x}</li>)}</ol></div>
          <div className="sl-col sl-col--result"><h4>So</h4><p>{v.result}</p></div>
        </div>
      </>
    );
  }
  if (slide.layout === "diagram") {
    const spots = ring((v.parts ?? []).length);
    return (
      <>
        {title}
        <div className="sl-diagram">
          <svg viewBox="0 0 1120 330" aria-hidden="true" focusable="false">
            {spots.map((s, i) => <line key={i} x1={s.cx} y1={s.cy} x2={s.x} y2={s.y} />)}
          </svg>
          <div className="sl-hub" style={{ left: `${(560 / 1120) * 100}%`, top: `${(150 / 330) * 100}%` }}>{v.center}</div>
          {(v.parts ?? []).map((part, i) => (
            <div key={i} className={`sl-part ${kindOf(i + 1)}`} style={{ left: `${(spots[i].x / 1120) * 100}%`, top: `${(spots[i].y / 330) * 100}%` }}>{part}</div>
          ))}
        </div>
        <Take>{v.takeaway}</Take>
      </>
    );
  }
  return null;
}
