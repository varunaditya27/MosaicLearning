import type { ReactNode } from "react";
import { Brand } from "@/components/brand/Brand";

/** The strip that stays at the top of the page. The byline and any action sit on the right. */
export function Masthead({ byline, className, children }: { byline?: string; className?: string; children?: ReactNode }) {
  return (
    <header className={className ? `masthead ${className}` : "masthead"}>
      <div className="container masthead-row">
        <Brand />
        <div className="masthead-end">
          {byline && <p className="byline">{byline}</p>}
          {children}
        </div>
      </div>
    </header>
  );
}
