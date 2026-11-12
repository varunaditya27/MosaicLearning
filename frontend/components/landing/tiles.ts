import type { Kind } from "@/lib/copy";

export type Tile = { kind: Kind; label: string; src: string; alt: string; width: number; height: number; area: string; from: [string, string] };

/** The four tiles of the brand mark, each showing a real output of the product. Grid areas are rows and columns of a 32 by 32 grid. */
export const TILES: Tile[] = [
  { kind: "read", label: "Notes", src: "/landing/tiles/notes.jpg", alt: "Notes on the human heart, in sections with short points",
    width: 600, height: 470, area: "1 / 1 / 15 / 19", from: ["-3rem", "-1rem"] },
  { kind: "practice", label: "Quiz", src: "/landing/tiles/quiz.jpg", alt: "A quiz with multiple-choice questions about the heart",
    width: 430, height: 480, area: "1 / 21 / 15 / 33", from: ["3rem", "-2rem"] },
  { kind: "watch", label: "Video", src: "/landing/tiles/cell.jpg", alt: "A frame from an explainer video: an animal cell with its parts labelled",
    width: 470, height: 700, area: "17 / 1 / 33 / 13", from: ["-3rem", "3rem"] },
  { kind: "present", label: "Slides", src: "/landing/tiles/slide.jpg", alt: "A slide with key points, a plain-words explanation and a check-yourself question",
    width: 520, height: 400, area: "17 / 15 / 33 / 33", from: ["3rem", "3rem"] },
];
