import type { Mood } from "../../types";

/** Every mouth is one closed path with the same kind of curves, so any two can blend into each other. Drawn around 0,0. */
export const MOUTH = {
  closed: "M-11 0 Q0 -1 11 0 Q0 4 -11 0 Z",
  smile: "M-14 -2 Q0 12 14 -2 Q0 5 -14 -2 Z",
  small: "M-9 -3 Q0 18 9 -3 Q0 1 -9 -3 Z",
  wide: "M-17 -5 Q0 28 17 -5 Q0 0 -17 -5 Z",
  flat: "M-10 1 Q0 0 10 1 Q0 6 -10 1 Z",
  worry: "M-12 7 Q0 -7 12 7 Q0 2 -12 7 Z",
  oo: "M-6 4 Q0 -4 6 4 Q0 12 -6 4 Z",
  side: "M-12 5 Q2 -3 16 4 Q2 3 -12 5 Z",
  teeth: "M-15 -4 Q0 9 15 -4 L12 5 Q0 14 -12 5 Z",
  round: "M-8 4 Q0 -6 8 4 Q0 14 -8 4 Z",
} as const;
export type MouthName = keyof typeof MOUTH;

/** Angles are degrees, turning clockwise. Arms hang straight down at 0; the left arm is the one on the left of the picture. */
export interface Pose {
  mouth: MouthName;
  eyes: "open" | "wide" | "happy";
  look: readonly [number, number];
  browL: number;
  browR: number;
  armL: number;
  elbowL: number;
  handL: number;
  armR: number;
  elbowR: number;
  handR: number;
  tilt: number;
}

const REST: Pose = { mouth: "smile", eyes: "open", look: [0, 0], browL: 0, browR: 0, armL: 0, elbowL: 0, handL: 0, armR: 0, elbowR: 0, handR: 0, tilt: 0 };

export const POSES: Record<Mood, Pose> = {
  idle: REST,
  hello: { ...REST, armL: 128, elbowL: 24, handL: -10, mouth: "wide", browL: 8, browR: 8 },
  curious: { ...REST, eyes: "wide", look: [0, -3], mouth: "small", browL: 14, browR: 14, tilt: 6 },
  thinking: { ...REST, look: [-5, -4], mouth: "flat", browL: 10, browR: -4, armR: -138, elbowR: -118, handR: 14, tilt: -5 },
  explaining: { ...REST, mouth: "small", armL: 58, elbowL: 52, handL: -8, armR: -28, elbowR: -22, handR: 6 },
  celebrating: { ...REST, eyes: "happy", mouth: "wide", armL: 152, elbowL: 14, armR: -152, elbowR: -14 },
  encouraging: { ...REST, browL: -6, browR: -6, armL: 74, elbowL: 22, handL: -12, tilt: 4 },
  oops: { ...REST, eyes: "wide", look: [0, 2], mouth: "worry", browL: -10, browR: 12, armR: -148, elbowR: -92, handR: 10 },
  unsure: { ...REST, look: [5, 1], mouth: "side", browR: 16, armR: -42, elbowR: -26, tilt: 3 },
};
