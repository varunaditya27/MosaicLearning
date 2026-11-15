import type { ReactNode } from "react";
import { GlyphTile } from "@/components/brand/Glyph";

/** A message about the job with the actions that follow from it. An alert gets a warning tile, anything else an info tile. */
export function Notice({ message, alert = true, children }: { message: string; alert?: boolean; children?: ReactNode }) {
  return (
    <div className="well notice" role={alert ? "alert" : undefined}>
      <GlyphTile name={alert ? "alert" : "info"} kind={alert ? "practice" : "read"} small />
      <p>{message}</p>
      {children && <div className="actions">{children}</div>}
    </div>
  );
}
