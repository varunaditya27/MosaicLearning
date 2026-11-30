import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "kind" | "paper";

/** A button in the tile style. `kind` takes the colour of the nearest `.kind-*` ancestor. `busy` disables it while its work runs. */
export function Button({ variant = "secondary", small, busy, className, type = "button", disabled, ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; small?: boolean; busy?: boolean }) {
  const classes = ["btn", `btn--${variant}`, small && "btn--small", className].filter(Boolean).join(" ");
  return <button type={type} className={classes} disabled={disabled || busy} aria-busy={busy || undefined} {...rest} />;
}
