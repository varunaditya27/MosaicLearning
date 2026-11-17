import type { ReactNode } from "react";
import type { Kind } from "@/lib/copy";

/** The product's icons: round-capped strokes on a 24 grid, drawn to sit on the colour-coded tiles. */
export const GLYPHS = {
  notes: <><rect x="5" y="3" width="14" height="18" rx="3" /><path d="M9 8h6M9 12h6M9 16h3" /></>,
  explanation: <path d="M5 5h14a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2h-7l-4 3v-3H5a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2z" />,
  quiz: <><circle cx="12" cy="12" r="9" /><path d="M9.6 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.4-1.1.9-1.1 1.7M12 17h.01" /></>,
  slides: <><rect x="3" y="4" width="18" height="12" rx="3" /><path d="M8 21h8M12 16v5" /></>,
  video: <><rect x="3" y="5" width="18" height="14" rx="3" /><path d="M10 9.5v5l4.5-2.5z" /></>,
  mic: <><rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" /></>,
  upload: <path d="M12 16V5M7.5 9.5 12 5l4.5 4.5M5 19h14" />,
  check: <path d="M5 12.5 9.5 17 19 7.5" />,
  cross: <path d="M6 6l12 12M18 6 6 18" />,
  alert: <><path d="M12 4 21 20H3z" /><path d="M12 10v4M12 17.3h.01" /></>,
  info: <><circle cx="12" cy="12" r="9" /><path d="M12 11v5M12 8h.01" /></>,
  trash: <path d="M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13" />,
  plus: <path d="M12 5v14M5 12h14" />,
  download: <path d="M12 5v11M7.5 11.5 12 16l4.5-4.5M5 19h14" />,
  copy: <><rect x="8" y="8" width="12" height="12" rx="2.5" /><path d="M4 15V7a3 3 0 0 1 3-3h8" /></>,
  print: <><path d="M7 9V4h10v5" /><path d="M7 17H5.5A2.5 2.5 0 0 1 3 14.5v-3A2.5 2.5 0 0 1 5.5 9h13a2.5 2.5 0 0 1 2.5 2.5v3a2.5 2.5 0 0 1-2.5 2.5H17" /><path d="M7 14h10v6H7z" /></>,
  arrow: <path d="M5 12h14M13.5 6.5 19 12l-5.5 5.5" />,
} satisfies Record<string, ReactNode>;

export type GlyphName = keyof typeof GLYPHS;

export function Glyph({ name, className = "" }: { name: GlyphName; className?: string }) {
  return <svg viewBox="0 0 24 24" className={`glyph ${className}`.trim()} aria-hidden="true" focusable="false">{GLYPHS[name]}</svg>;
}

/** A glyph on a small tile in the colour of its kind. Decoration only: the words next to it carry the meaning. */
export function GlyphTile({ name, kind, small = false }: { name: GlyphName; kind: Kind; small?: boolean }) {
  return <span className={`glyph-tile kind-${kind}${small ? " glyph-tile--small" : ""}`} aria-hidden="true"><Glyph name={name} /></span>;
}

/** The glyph for a kind of material, whatever the screen calls it. */
export function glyphOf(format: string): GlyphName {
  if (format === "animation" || format === "narrated_video") return "video";
  return (format in GLYPHS ? format : "notes") as GlyphName;
}
