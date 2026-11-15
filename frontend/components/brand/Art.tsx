import { GLYPHS } from "./Glyph";

/** Drawn scenes for empty, finished and failed screens. All are the Mosaic's four tiles, each on its hard edge. */
export type ArtName = "mosaic" | "missing" | "done" | "listening" | "broken";

const TILES = [
  { x: 0, y: 0, w: 81, h: 63, kind: "read" },
  { x: 90, y: 0, w: 54, h: 63, kind: "practice" },
  { x: 0, y: 72, w: 54, h: 72, kind: "watch" },
  { x: 63, y: 72, w: 81, h: 72, kind: "present" },
] as const;
const LIFT = 7;

function Tile({ x, y, w, h, kind, rotate = 0 }: { x: number; y: number; w: number; h: number; kind: string; rotate?: number }) {
  return (
    <g transform={rotate ? `rotate(${rotate} ${x + w / 2} ${y + h / 2})` : undefined}>
      <rect x={x} y={y + LIFT} width={w} height={h} rx="14" fill={`var(--kind-${kind}-edge)`} />
      <rect x={x} y={y} width={w} height={h} rx="14" fill={`var(--kind-${kind})`} />
    </g>
  );
}

function Mark({ name, x, y, size = 36, light = false }: { name: keyof typeof GLYPHS; x: number; y: number; size?: number; light?: boolean }) {
  return (
    <g transform={`translate(${x} ${y}) scale(${size / 24})`} fill="none" stroke={light ? "var(--color-accent-ink)" : "var(--color-ink)"} strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      {GLYPHS[name]}
    </g>
  );
}

export function Art({ name }: { name: ArtName }) {
  return (
    <svg className="art" viewBox="0 0 156 166" aria-hidden="true" focusable="false">
      {name === "mosaic" && TILES.map((t) => <Tile key={t.kind} {...t} />)}
      {name === "missing" && (
        <>
          {TILES.slice(0, 3).map((t) => <Tile key={t.kind} {...t} />)}
          <rect x="63" y="72" width="81" height="72" rx="14" fill="none" stroke="var(--color-line)" strokeWidth="3" strokeDasharray="9 8" />
        </>
      )}
      {name === "done" && (
        <>
          {TILES.map((t) => <Tile key={t.kind} {...t} />)}
          <circle cx="72" cy="68" r="26" fill="var(--color-ink)" />
          <Mark name="check" x={54} y={50} light />
        </>
      )}
      {name === "listening" && (
        <>
          <Tile x={0} y={22} w={72} h={72} kind="present" />
          <Mark name="mic" x={18} y={40} size={36} light />
          <Tile x={84} y={52} w={18} h={42} kind="watch" />
          <Tile x={108} y={22} w={18} h={72} kind="practice" />
          <Tile x={132} y={42} w={18} h={52} kind="read" />
        </>
      )}
      {name === "broken" && (
        <>
          <Tile {...TILES[0]} />
          <Tile {...TILES[2]} />
          <Tile {...TILES[3]} />
          <Tile {...TILES[1]} rotate={9} />
          <Mark name="alert" x={96} y={14} size={30} />
        </>
      )}
    </svg>
  );
}
