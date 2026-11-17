"use client";

import { Glyph } from "@/components/brand/Glyph";
import { useState } from "react";
import { Button } from "@/components/ui/Button";

/** The code a teacher reads out or writes on the board. The copy button needs a secure page; it fails quietly otherwise. */
export function JoinCode({ code }: { code: string }) {
  const [copied, setCopied] = useState(false);
  async function copy() {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
    } catch { /* the code stays visible to read out */ }
  }
  return (
    <div className="join-code">
      <span className="join-code__label meta">Join code</span>
      <strong className="join-code__value num" aria-label={`Join code ${code.split("").join(" ")}`}>{code}</strong>
      <Button small onClick={() => void copy()} aria-live="polite">{copied ? <><Glyph name="check" />Copied</> : <><Glyph name="copy" />Copy</>}</Button>
    </div>
  );
}
