import Link from "next/link";
import { Logo } from "./Logo";

/** The mark and the name, linking home. */
export function Brand() {
  return (
    <Link className="brand" href="/" aria-label="Mosaic Learning, home">
      <Logo />
      <span className="wordmark"><strong>Mosaic</strong> Learning</span>
    </Link>
  );
}
