import { Brand } from "@/components/brand/Brand";

/** The strip that stays at the top of the tool while the page scrolls. */
export function Masthead({ byline }: { byline?: string }) {
  return (
    <header className="masthead">
      <div className="container masthead-row">
        <Brand />
        {byline && <p className="byline">{byline}</p>}
      </div>
    </header>
  );
}
