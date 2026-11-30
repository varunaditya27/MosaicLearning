"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { asApiError, type ApiError } from "@/lib/api/engine";

/** Runs a loader on mount, whenever `reload` is called, and after a failure when the device comes back online. `data` stays on screen while a reload runs. */
export function useAsync<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<ApiError | null>(null);
  const [tick, setTick] = useState(0);
  const latest = useRef(load);

  useEffect(() => { latest.current = load; });
  useEffect(() => {
    let live = true;
    latest.current().then(
      (value) => { if (live) { setData(value); setError(null); } },
      (e) => { if (live) setError(asApiError(e)); },
    );
    return () => { live = false; };
  }, [tick]);

  const reload = useCallback(() => setTick((n) => n + 1), []);
  // A load that failed is tried again by itself when the device comes back online.
  useEffect(() => {
    if (!error) return;
    window.addEventListener("online", reload);
    return () => window.removeEventListener("online", reload);
  }, [error, reload]);

  return { data, error, loading: data === null && error === null, reload };
}
