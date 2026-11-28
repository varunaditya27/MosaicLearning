import type { ComponentType } from "react";

/** The feelings a screen can ask for. A character must draw something sensible for every one of them. */
export type Mood =
  | "idle" | "hello" | "curious" | "thinking" | "explaining"
  | "celebrating" | "encouraging" | "oops" | "unsure";

export interface CharacterProps {
  mood: Mood;
  /** False when the person asked for reduced motion: draw the mood as a still picture and run no animation. */
  animate: boolean;
  /** The eyes and head follow the pointer, for the character that stands beside the page's main picture. */
  follow?: boolean;
}

/** A character is one folder under `characters/`. It draws itself as an `<svg>` and moves itself. */
export interface Character {
  name: string;
  Component: ComponentType<CharacterProps>;
}
