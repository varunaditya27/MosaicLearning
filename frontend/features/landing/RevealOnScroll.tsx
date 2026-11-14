"use client";

import { useEffect } from "react";

/** Marks each [data-reveal] element once it is on screen. The page is fully visible without this; the CSS only hides it while this can run. */
export function RevealOnScroll() {
  useEffect(() => {
    document.documentElement.classList.add("js");
    const seen = new IntersectionObserver((entries) => {
      for (const e of entries) {
        if (e.isIntersecting) {
          (e.target as HTMLElement).dataset.in = "";
          seen.unobserve(e.target);
        }
      }
    }, { threshold: 0.15 });
    document.querySelectorAll("[data-reveal]").forEach((el) => seen.observe(el));
    return () => seen.disconnect();
  }, []);
  return null;
}
