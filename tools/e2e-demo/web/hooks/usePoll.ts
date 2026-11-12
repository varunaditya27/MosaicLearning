"use client";

import { useCallback, useEffect, useRef, useState } from "react";

/**
 * Calls `load` now and then every `intervalMs` while `active(data)` is true. Returns the latest data,
 * the latest error, and a `refresh` to reload on demand (e.g. after a mutation).
 */
export function usePoll<T>(
  load: (signal: AbortSignal) => Promise<T>,
  { intervalMs = 1500, active = () => true }: { intervalMs?: number; active?: (data: T | undefined) => boolean } = {},
) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<unknown>();
  const [tick, setTick] = useState(0);
  const loadRef = useRef(load);
  const activeRef = useRef(active);
  useEffect(() => {
    loadRef.current = load;
    activeRef.current = active;
  });

  useEffect(() => {
    const ctrl = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let latest: T | undefined;
    const run = async () => {
      try {
        latest = await loadRef.current(ctrl.signal);
        setData(latest);
        setError(undefined);
      } catch (e) {
        if (ctrl.signal.aborted) return;
        setError(e);
      }
      if (!ctrl.signal.aborted && activeRef.current(latest)) timer = setTimeout(run, intervalMs);
    };
    run();
    return () => {
      ctrl.abort();
      if (timer) clearTimeout(timer);
    };
  }, [intervalMs, tick]);

  const refresh = useCallback(() => setTick((t) => t + 1), []);
  return { data, error, refresh, setData };
}
