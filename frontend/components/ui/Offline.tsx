"use client";

import { useSyncExternalStore } from "react";
import { Glyph } from "@/components/brand/Glyph";

const subscribe = (change: () => void) => {
  window.addEventListener("online", change);
  window.addEventListener("offline", change);
  return () => { window.removeEventListener("online", change); window.removeEventListener("offline", change); };
};

/** A strip at the top of the page while the device has no connection. Nothing is saved until it comes back. */
export function Offline() {
  const online = useSyncExternalStore(subscribe, () => navigator.onLine, () => true);
  if (online) return null;
  return (
    <p className="offline" role="status"><Glyph name="alert" className="inline-glyph" /> You are offline. Changes will not be saved until the connection is back.</p>
  );
}
