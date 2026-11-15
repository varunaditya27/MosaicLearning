import type { ReactNode } from "react";
import { MOUTH, type Pose } from "./poses";

/**
 * Ari's drawing. Every part that moves is a group named by `data-part`, and every joint sits at the origin of its own
 * group (see `Pivot`), so turning a part turns it about its joint. `motion.ts` finds the parts by those names.
 */

const SKIN = "#c98a5b", SKIN_EDGE = "#a86d43", HAIR = "#1c2559", GOLD = "#ffd34a", GOLD_EDGE = "#c99a10";
const INK = "#0d172f", PAPER = "#fbfbf5", TROUSERS = "#233067", SHOES = "#6b4a35", SHOES_EDGE = "#4a3224", BAG = "#d9a441", BAG_EDGE = "#a67a22";
const tile = (kind: string) => ({ fill: `var(--kind-${kind})`, edge: `var(--kind-${kind}-edge)` });
const SCARF = ["read", "practice", "present", "watch"] as const;
const THREAD = "M84 146 C76 126 66 108 62 70 C63.4 68.9 67.3 65.4 70.2 63.7 C73.1 62.0 76.3 60.8 79.3 60.0 C82.3 59.2 85.4 59.0 88.1 59.2 C90.8 59.3 93.4 60.1 95.5 61.0 C97.5 62.0 99.2 63.5 100.3 65.0 C101.4 66.5 102.0 68.3 102.0 70.0 C102.0 71.7 101.4 73.5 100.3 75.0 C99.2 76.5 97.5 78.0 95.5 79.0 C93.4 79.9 90.8 80.7 88.1 80.8 C85.4 81.0 82.3 80.8 79.3 80.0 C76.3 79.2 73.1 78.0 70.2 76.3 C67.3 74.6 64.4 72.4 62.0 70.0 C59.6 67.6 57.4 64.7 55.7 61.8 C54.0 58.9 52.8 55.7 52.0 52.7 C51.2 49.7 51.0 46.6 51.2 43.9 C51.3 41.2 52.1 38.6 53.0 36.5 C54.0 34.5 55.5 32.8 57.0 31.7 C58.5 30.6 60.3 30.0 62.0 30.0 C63.7 30.0 65.5 30.6 67.0 31.7 C68.5 32.8 70.0 34.5 71.0 36.5 C71.9 38.6 72.7 41.2 72.8 43.9 C73.0 46.6 72.8 49.7 72.0 52.7 C71.2 55.7 70.0 58.9 68.3 61.8 C66.6 64.7 64.4 67.6 62.0 70.0 C59.6 72.4 56.7 74.6 53.8 76.3 C50.9 78.0 47.7 79.2 44.7 80.0 C41.7 80.8 38.6 81.0 35.9 80.8 C33.2 80.7 30.6 79.9 28.5 79.0 C26.5 78.0 24.8 76.5 23.7 75.0 C22.6 73.5 22.0 71.7 22.0 70.0 C22.0 68.3 22.6 66.5 23.7 65.0 C24.8 63.5 26.5 62.0 28.5 61.0 C30.6 60.1 33.2 59.3 35.9 59.2 C38.6 59.0 41.7 59.2 44.7 60.0 C47.7 60.8 50.9 62.0 53.8 63.7 C56.7 65.4 59.6 67.6 62.0 70.0 C64.4 72.4 66.6 75.3 68.3 78.2 C70.0 81.1 71.2 84.3 72.0 87.3 C72.8 90.3 73.0 93.4 72.8 96.1 C72.7 98.8 71.9 101.4 71.0 103.5 C70.0 105.5 68.5 107.2 67.0 108.3 C65.5 109.4 63.7 110.0 62.0 110.0 C60.3 110.0 58.5 109.4 57.0 108.3 C55.5 107.2 54.0 105.5 53.0 103.5 C52.1 101.4 51.3 98.8 51.2 96.1 C51.0 93.4 51.2 90.3 52.0 87.3 C52.8 84.3 54.0 81.1 55.7 78.2 C57.4 75.3 60.9 71.4 62.0 70.0";

function Block({ x, y, w, h, r, fill, edge, lift = 6 }: { x: number; y: number; w: number; h: number; r: number; fill: string; edge: string; lift?: number }) {
  return (
    <>
      <rect x={x} y={y + lift} width={w} height={h} rx={r} fill={edge} />
      <rect x={x} y={y} width={w} height={h} rx={r} fill={fill} />
    </>
  );
}

/** A group whose own origin is the joint at (x, y): children are drawn in picture coordinates, the group turns about the joint. */
function Pivot({ at: [x, y], part, transform, children }: { at: readonly [number, number]; part: string; transform?: string; children: ReactNode }) {
  return (
    <g transform={`translate(${x} ${y})`}>
      <g data-part={part} transform={transform}>
        <g transform={`translate(${-x} ${-y})`}>{children}</g>
      </g>
    </g>
  );
}

function Arm({ side, at, angle, elbow }: { side: "l" | "r"; at: readonly [number, number]; angle: number; elbow: number }) {
  const sleeve = tile("present");
  return (
    <g transform={`translate(${at[0]} ${at[1]})`}>
      <g data-part={`arm-${side}`} transform={angle ? `rotate(${angle})` : undefined}>
        <rect x={-9} y={5} width={18} height={30} rx={9} fill={SKIN_EDGE} />
        <rect x={-9} y={0} width={18} height={30} rx={9} fill={SKIN} />
        <Block x={-10} y={-4} w={20} h={30} r={9} {...sleeve} lift={4} />
        <g transform="translate(0 32)">
          <g data-part={`fore-${side}`} transform={elbow ? `rotate(${elbow})` : undefined}>
            <rect x={-8} y={-4} width={16} height={30} rx={8} fill={SKIN} />
            <circle cx={0} cy={27} r={11} fill={SKIN} />
            <circle cx={side === "l" ? 10 : -10} cy={22} r={5} fill={SKIN} />
          </g>
        </g>
      </g>
    </g>
  );
}

const TAIL = [[204, 164, 16], [224, 178, 34], [236, 202, 52], [240, 228, 70]] as const;
const DOTS = [[0, "read"], [90, "practice"], [180, "present"], [270, "watch"]] as const;

export function Rig({ pose }: { pose: Pose }) {
  const wide = pose.eyes === "wide";
  return (
    <g transform="translate(160 322)">
      <g data-part="figure">
        <g transform="translate(-160 -322)">
          <g>
            {TAIL.map(([x, y, a], i) => (
              <g key={i} data-part={`scarf-${i + 1}`} transform={`rotate(${a} ${x + 17} ${y + 10})`}>
                <Block x={x} y={y} w={34} h={20} r={7} {...tile(SCARF[i])} lift={4} />
              </g>
            ))}
          </g>
          <Block x={124} y={262} w={76} h={42} r={16} fill={TROUSERS} edge={INK} lift={5} />
          <Block x={120} y={296} w={42} h={26} r={10} fill={SHOES} edge={SHOES_EDGE} lift={4} />
          <Block x={164} y={296} w={42} h={26} r={10} fill={SHOES} edge={SHOES_EDGE} lift={4} />
          <Pivot at={[162, 272]} part="body">
            <Block x={112} y={176} w={100} h={96} r={32} {...tile("present")} lift={8} />
            <Block x={112} y={238} w={100} h={14} r={6} {...tile("read")} lift={4} />
          </Pivot>
          <Block x={94} y={226} w={40} h={34} r={10} fill={BAG} edge={BAG_EDGE} lift={5} />
          <Arm side="r" at={[202, 186]} angle={pose.armR} elbow={pose.elbowR} />
          <Arm side="l" at={[122, 186]} angle={pose.armL} elbow={pose.elbowL} />
          <g>
            {SCARF.map((k, i) => <Block key={k} x={116 + i * 22} y={160} w={23} h={26} r={8} {...tile(k)} lift={4} />)}
          </g>
          <Pivot at={[160, 160]} part="head-sway">
            <Pivot at={[160, 160]} part="head" transform={pose.tilt ? `rotate(${pose.tilt})` : undefined}>
              <path d="M100 118 C92 60 132 40 162 44 C196 40 230 66 220 120 C218 138 212 150 206 156 L114 156 C108 150 102 136 100 118 Z" fill={HAIR} />
              <Pivot at={[162, 52]} part="tuft">
                <path d="M150 48 C142 22 176 14 184 34 C172 32 164 40 168 52 Z" fill={HAIR} />
              </Pivot>
              <path d="M112 112 l-17 -9 l6 22 Z" fill={SKIN} />
              <path d="M208 112 l17 -9 l-6 22 Z" fill={SKIN} />
              <ellipse cx={160} cy={121} rx={50} ry={52} fill={SKIN_EDGE} />
              <ellipse cx={160} cy={116} rx={50} ry={52} fill={SKIN} />
              <g data-part="eyes-open" opacity={pose.eyes === "happy" ? 0 : 1}>
                {[138, 182].map((cx) => (
                  <Pivot key={cx} at={[cx, 116]} part="eye" transform={wide ? "scale(1.12)" : undefined}>
                    <circle cx={cx} cy={116} r={11} fill={PAPER} />
                    <g data-part="pupil" transform={`translate(${pose.look[0]} ${pose.look[1]})`}>
                      <circle cx={cx} cy={116} r={6} fill={INK} />
                      <circle cx={cx + 2} cy={113} r={1.8} fill={PAPER} />
                    </g>
                  </Pivot>
                ))}
              </g>
              <g data-part="eyes-happy" opacity={pose.eyes === "happy" ? 1 : 0} fill="none" stroke={INK} strokeWidth={4.5} strokeLinecap="round">
                <path d="M129 120 q9 -14 18 0" />
                <path d="M173 120 q9 -14 18 0" />
              </g>
              <Pivot at={[138, 100]} part="brow-l" transform={pose.browL ? `rotate(${-pose.browL})` : undefined}>
                <path d="M128 100 L148 100" stroke={HAIR} strokeWidth={4.5} strokeLinecap="round" />
              </Pivot>
              <Pivot at={[182, 100]} part="brow-r" transform={pose.browR ? `rotate(${pose.browR})` : undefined}>
                <path d="M172 100 L192 100" stroke={HAIR} strokeWidth={4.5} strokeLinecap="round" />
              </Pivot>
              <circle cx={124} cy={134} r={7} fill="var(--kind-practice)" opacity={0.5} />
              <circle cx={196} cy={134} r={7} fill="var(--kind-practice)" opacity={0.5} />
              <g transform="translate(160 140)">
                <path data-part="mouth-shape" d={MOUTH[pose.mouth]} fill={INK} stroke={INK} strokeWidth={3} strokeLinejoin="round" />
              </g>
              <path d="M108 108 C104 66 138 50 166 54 C196 52 222 78 214 108 C204 90 194 84 180 84 C170 98 142 96 130 84 C118 90 110 98 108 108 Z" fill={HAIR} />
              <path d="M146 62 C164 56 188 62 198 80" fill="none" stroke={GOLD} strokeWidth={4} strokeLinecap="round" />
            </Pivot>
          </Pivot>
          <Pivot at={[62, 70]} part="thread">
            <path d={THREAD} fill="none" stroke={GOLD_EDGE} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" transform="translate(0 4)" />
            <path d={THREAD} fill="none" stroke={GOLD} strokeWidth={7} strokeLinecap="round" strokeLinejoin="round" />
            {DOTS.map(([deg, kind]) => {
              const x = 62 + 22 * Math.cos((deg * Math.PI) / 180), y = 70 + 22 * Math.sin((deg * Math.PI) / 180);
              const { fill, edge } = tile(kind);
              return (
                <g key={kind}>
                  <circle cx={x} cy={y + 3} r={7} fill={edge} />
                  <circle cx={x} cy={y} r={7} fill={fill} />
                </g>
              );
            })}
          </Pivot>
        </g>
      </g>
    </g>
  );
}
