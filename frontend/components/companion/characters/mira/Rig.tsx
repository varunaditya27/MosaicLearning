import type { ReactNode } from "react";
import { MOUTH, type Pose } from "./poses";

/**
 * Mira's drawing: a young woman teacher with glasses, a blue tunic and a lanyard whose badge is the four-tile mark. Every part
 * that moves is a group named by `data-part`, and every joint sits at the origin of its own group (see `Pivot`), so turning a
 * part turns it about its joint. `motion.ts` finds the parts by those names. The Manim version in the video engine uses the
 * same coordinates, 280 wide and 340 tall with y pointing down.
 */

const SKIN = "#f3cfae", SKIN_EDGE = "#dba983", HAIR = "#2a1d2e", HAIR_LIGHT = "#5a4560", GOLD = "#ffd34a", GOLD_EDGE = "#c99a10";
const INK = "#0d172f", PAPER = "#fbfbf5", TROUSERS = "#233067", SHOE = "#fbfbf5", SHOE_EDGE = "#c4c4b6", IRIS = "#3b2a20";
const tile = (kind: string) => ({ fill: `var(--kind-${kind})`, edge: `var(--kind-${kind}-edge)` });
const BADGE = [["read", 0, 0], ["practice", 1, 0], ["watch", 0, 1], ["present", 1, 1]] as const;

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

function Arm({ side, at, angle, elbow, hand }: { side: "l" | "r"; at: readonly [number, number]; angle: number; elbow: number; hand: number }) {
  const sleeve = tile("present");
  return (
    <g transform={`translate(${at[0]} ${at[1]})`}>
      <g data-part={`arm-${side}`} transform={angle ? `rotate(${angle})` : undefined}>
        <rect x={-9} y={5} width={18} height={30} rx={9} fill={SKIN_EDGE} />
        <rect x={-9} y={0} width={18} height={30} rx={9} fill={SKIN} />
        <Block x={-10.5} y={-4} w={21} h={32} r={10} {...sleeve} lift={4} />
        <rect x={-10.5} y={20} width={21} height={7} rx={3.5} fill={GOLD} />
        <g transform="translate(0 32)">
          <g data-part={`fore-${side}`} transform={elbow ? `rotate(${elbow})` : undefined}>
            <rect x={-8} y={-4} width={16} height={30} rx={8} fill={SKIN} />
            <g transform="translate(0 26)">
              <g data-part={`hand-${side}`} transform={hand ? `rotate(${hand})` : undefined}>
                <ellipse cx={0} cy={9} rx={10.5} ry={11.5} fill={SKIN} />
                <ellipse cx={side === "l" ? 10 : -10} cy={5} rx={4.5} ry={6.5} fill={SKIN} transform={`rotate(${side === "l" ? -20 : 20} ${side === "l" ? 10 : -10} 5)`} />
                <path d={`M-5 16 Q0 19 5 16`} fill="none" stroke={SKIN_EDGE} strokeWidth={1.6} strokeLinecap="round" opacity={0.6} />
              </g>
            </g>
          </g>
        </g>
      </g>
    </g>
  );
}

export function Rig({ pose }: { pose: Pose }) {
  const wide = pose.eyes === "wide";
  const present = tile("present"), read = tile("read");
  return (
    <g transform="translate(140 322)">
      <g data-part="figure">
        <g transform="translate(-140 -322)">
          <ellipse cx={140} cy={326} rx={62} ry={7} fill={INK} opacity={0.12} />
          <Block x={108} y={258} w={64} h={46} r={16} fill={TROUSERS} edge={INK} lift={5} />
          <Block x={110} y={292} w={26} h={30} r={11} fill={TROUSERS} edge={INK} lift={4} />
          <Block x={144} y={292} w={26} h={30} r={11} fill={TROUSERS} edge={INK} lift={4} />
          <Block x={102} y={304} w={40} h={22} r={11} fill={SHOE} edge={SHOE_EDGE} lift={4} />
          <Block x={138} y={304} w={40} h={22} r={11} fill={SHOE} edge={SHOE_EDGE} lift={4} />
          <rect x={106} y={318} width={32} height={5} rx={2.5} fill="var(--kind-practice)" />
          <rect x={142} y={318} width={32} height={5} rx={2.5} fill="var(--kind-practice)" />
          <Pivot at={[140, 262]} part="body">
            <rect x={131} y={146} width={18} height={26} rx={8} fill={SKIN_EDGE} />
            <path d="M104 178 C104 166 120 160 140 160 C160 160 176 166 176 178 L184 264 C184 274 178 280 168 280 L112 280 C102 280 96 274 96 264 Z" fill={present.edge} transform="translate(0 6)" />
            <path d="M104 178 C104 166 120 160 140 160 C160 160 176 166 176 178 L184 264 C184 274 178 280 168 280 L112 280 C102 280 96 274 96 264 Z" fill={present.fill} />
            <rect x={96} y={266} width={88} height={14} rx={7} fill={read.fill} />
            <path d="M124 160 L140 184 L156 160 Z" fill={PAPER} />
            <path d="M130 160 L140 175 L150 160 Z" fill={SKIN} />
          </Pivot>
          <Pivot at={[140, 164]} part="lanyard">
            <path d="M127 162 L140 208 M153 162 L140 208" fill="none" stroke={GOLD} strokeWidth={4} strokeLinecap="round" />
            <rect x={130} y={206} width={20} height={26} rx={5} fill={GOLD_EDGE} transform="translate(0 3)" />
            <rect x={130} y={206} width={20} height={26} rx={5} fill={PAPER} />
            {BADGE.map(([kind, cx, cy]) => <rect key={kind} x={133 + cx * 8} y={210 + cy * 8} width={7} height={7} rx={2} fill={`var(--kind-${kind})`} />)}
          </Pivot>
          <Arm side="r" at={[176, 184]} angle={pose.armR} elbow={pose.elbowR} hand={pose.handR} />
          <Arm side="l" at={[104, 184]} angle={pose.armL} elbow={pose.elbowL} hand={pose.handL} />
          <Pivot at={[140, 166]} part="turn">
          <Pivot at={[140, 166]} part="head-sway">
            <Pivot at={[140, 166]} part="head" transform={pose.tilt ? `rotate(${pose.tilt})` : undefined}>
              <path d="M88 112 C84 56 118 36 142 38 C176 36 198 62 192 112 C192 136 196 154 188 164 C176 168 166 160 162 150 L118 150 C114 160 104 168 92 164 C84 154 88 134 88 112 Z" fill={HAIR} />
              <ellipse cx={94} cy={124} rx={7} ry={10} fill={SKIN} />
              <ellipse cx={186} cy={124} rx={7} ry={10} fill={SKIN} />
              <ellipse cx={140} cy={122} rx={46} ry={50} fill={SKIN_EDGE} />
              <ellipse cx={140} cy={118} rx={46} ry={50} fill={SKIN} />
              <circle cx={111} cy={134} r={7} fill="var(--kind-practice)" opacity={0.45} />
              <circle cx={169} cy={134} r={7} fill="var(--kind-practice)" opacity={0.45} />
              <path d="M140 118 C136 128 137 132 142 131" fill="none" stroke={SKIN_EDGE} strokeWidth={3.4} strokeLinecap="round" />
              <g data-part="eyes-open" opacity={pose.eyes === "happy" ? 0 : 1}>
                {[122, 158].map((cx) => (
                  <Pivot key={cx} at={[cx, 114]} part="eye" transform={wide ? "scale(1.12)" : undefined}>
                    <ellipse cx={cx} cy={114} rx={9} ry={10} fill={PAPER} />
                    <g data-part="gaze">
                      <g data-part="pupil" transform={`translate(${pose.look[0]} ${pose.look[1]})`}>
                        <circle cx={cx} cy={114} r={6.2} fill={IRIS} />
                        <circle cx={cx} cy={114} r={3.1} fill={INK} />
                        <circle cx={cx + 2.2} cy={111.5} r={1.8} fill={PAPER} />
                      </g>
                    </g>
                  </Pivot>
                ))}
              </g>
              <g data-part="eyes-happy" opacity={pose.eyes === "happy" ? 1 : 0} fill="none" stroke={INK} strokeWidth={4.2} strokeLinecap="round">
                <path d="M113 118 q9 -13 18 0" />
                <path d="M149 118 q9 -13 18 0" />
              </g>
              <g fill="#ffffff" fillOpacity={0.16} stroke={INK} strokeWidth={3.2}>
                <circle cx={122} cy={114} r={15.5} />
                <circle cx={158} cy={114} r={15.5} />
              </g>
              <path d="M137.5 112 Q140 109 142.5 112 M106.6 111 L97 108 M173.4 111 L183 108" fill="none" stroke={INK} strokeWidth={3.2} strokeLinecap="round" />
              <path d="M112 109 L106 103 M168 109 L174 103" fill="none" stroke={INK} strokeWidth={2.6} strokeLinecap="round" />
              <path d="M112 106 C116 100 124 99 130 103" fill="none" stroke="#ffffff" strokeWidth={2.4} strokeLinecap="round" opacity={0.55} />
              <Pivot at={[122, 93]} part="brow-l" transform={pose.browL ? `rotate(${-pose.browL})` : undefined}>
                <path d="M109 94 Q122 88 135 93" stroke={HAIR} strokeWidth={5} strokeLinecap="round" fill="none" />
              </Pivot>
              <Pivot at={[158, 93]} part="brow-r" transform={pose.browR ? `rotate(${pose.browR})` : undefined}>
                <path d="M145 93 Q158 88 171 94" stroke={HAIR} strokeWidth={5} strokeLinecap="round" fill="none" />
              </Pivot>
              <g transform="translate(140 144)">
                <path data-part="mouth-shape" d={MOUTH[pose.mouth]} fill={INK} stroke={INK} strokeWidth={3} strokeLinejoin="round" />
              </g>
              <path d="M92 108 C90 66 116 46 144 50 C172 48 192 70 188 106 C182 90 172 80 158 78 C152 90 128 92 118 80 C106 84 96 94 92 108 Z" fill={HAIR} />
              <path d="M118 62 C134 54 158 56 172 68" fill="none" stroke={HAIR_LIGHT} strokeWidth={3.2} strokeLinecap="round" opacity={0.8} />
              <Pivot at={[146, 52]} part="lock">
                <path d="M138 52 C128 26 162 16 168 38 C158 36 152 44 154 54 Z" fill={HAIR} />
              </Pivot>
            </Pivot>
          </Pivot>
          </Pivot>
        </g>
      </g>
    </g>
  );
}
