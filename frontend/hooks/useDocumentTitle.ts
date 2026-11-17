"use client";

import { useEffect } from "react";

/** Puts a loaded name in the browser tab. The route's own title stays until the name is known. */
export function useDocumentTitle(name: string | undefined) {
  useEffect(() => {
    if (name) document.title = `${name} | Mosaic Learning`;
  }, [name]);
}
