"use client";

import type { ReactNode } from "react";
import { Art, type ArtName } from "@/components/brand/Art";
import { Companion } from "@/components/companion/Companion";
import type { Mood } from "@/components/companion/types";
import { useMascotAllowed } from "@/features/auth/session";
import type { Kind } from "@/lib/copy";

/** A screen with nothing on it, finished, or failed: a drawn scene (or the mascot, when `mood` is given), what happened and what to do next. */
export function EmptyState({ art, mood, kind, title, level = 2, role, children, actions }: {
  art?: ArtName; mood?: Mood; kind: Kind; title: string; level?: 1 | 2; role?: "alert" | "status"; children: ReactNode; actions?: ReactNode;
}) {
  const Heading = level === 1 ? "h1" : "h2";
  const showMascot = useMascotAllowed();
  return (
    <section className={`empty kind-${kind}`} role={role}>
      {mood && showMascot ? <Companion mood={mood} /> : art && <Art name={art} />}
      <div className="empty__copy">
        <Heading>{title}</Heading>
        <p>{children}</p>
        {actions && <div className="actions">{actions}</div>}
      </div>
    </section>
  );
}
