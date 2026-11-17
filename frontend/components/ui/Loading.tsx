import { Companion } from "@/components/companion/Companion";

/** The placeholder while a page loads: a grey block, and the mascot thinking beside it for people who may see her. */
export function Loading({ count = 1 }: { count?: number }) {
  return (
    <div className="loading" aria-busy="true">
      <Companion mood="thinking" className="loading__companion" />
      <div className="lib-grid">{Array.from({ length: count }, (_, i) => <div key={i} className="skeleton" />)}</div>
    </div>
  );
}
