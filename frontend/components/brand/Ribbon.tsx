/** A strip of tiles in the four colours and uneven sizes, used between sections. Decoration only. */
const PIECES = [
  ["read", 5], ["watch", 3], ["practice", 4], ["present", 6], ["watch", 2], ["read", 4], ["present", 3], ["practice", 5],
  ["read", 3], ["watch", 5], ["present", 4], ["practice", 3], ["read", 6], ["watch", 3], ["present", 5], ["practice", 3],
] as const;

export function Ribbon() {
  return (
    <div className="ribbon" aria-hidden="true">
      {PIECES.map(([kind, span], i) => <span key={i} className={`ribbon__tile kind-${kind}`} style={{ gridColumn: `span ${span}` }} />)}
    </div>
  );
}
