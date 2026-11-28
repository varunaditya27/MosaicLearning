"use client";

import { useSyncExternalStore } from "react";
import { useMascotAllowed } from "@/features/auth/session";
import { character } from "./active";
import type { Mood } from "./types";

const QUERY = "(prefers-reduced-motion: reduce)";
const subscribe = (notify: () => void) => {
  const query = window.matchMedia(QUERY);
  query.addEventListener("change", notify);
  return () => query.removeEventListener("change", notify);
};

/** The mascot. Screens use only this: they say what the mascot feels, never how it is drawn. It is decoration, so it is hidden from screen readers. */
export function Companion({ mood = "idle", className, follow = false }: { mood?: Mood; className?: string; follow?: boolean }) {
  const reduced = useSyncExternalStore(subscribe, () => window.matchMedia(QUERY).matches, () => true);
  const allowed = useMascotAllowed();
  if (!allowed) return null;
  return (
    <span className={className ? `companion ${className}` : "companion"}>
      <character.Component mood={mood} animate={!reduced} follow={follow} />
    </span>
  );
}
