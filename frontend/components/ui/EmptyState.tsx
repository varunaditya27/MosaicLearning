import type { ReactNode } from "react";
import { Art, type ArtName } from "@/components/brand/Art";
import type { Kind } from "@/lib/copy";

/** A screen with nothing on it, finished, or failed: a drawn scene, what happened and what to do next. */
export function EmptyState({ art, kind, title, level = 2, role, children, actions }: {
  art: ArtName; kind: Kind; title: string; level?: 1 | 2; role?: "alert" | "status"; children: ReactNode; actions?: ReactNode;
}) {
  const Heading = level === 1 ? "h1" : "h2";
  return (
    <section className={`empty kind-${kind}`} role={role}>
      <Art name={art} />
      <div className="empty__copy">
        <Heading>{title}</Heading>
        <p>{children}</p>
        {actions && <div className="actions">{actions}</div>}
      </div>
    </section>
  );
}
