import type { ButtonHTMLAttributes } from "react";

type Variant = "primary" | "secondary" | "kind" | "paper";

/** A button in the tile style. `kind` takes the colour of the nearest `.kind-*` ancestor. */
export function Button({ variant = "secondary", small, className, type = "button", ...rest }:
  ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant; small?: boolean }) {
  const classes = ["btn", `btn--${variant}`, small && "btn--small", className].filter(Boolean).join(" ");
  return <button type={type} className={classes} {...rest} />;
}
