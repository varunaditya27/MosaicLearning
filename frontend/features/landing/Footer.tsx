import Link from "next/link";
import { Logo } from "@/components/brand/Logo";

export function Footer() {
  return (
    <footer className="lp-footer">
      <div className="container">
        <p className="lp-footer__name" aria-hidden="true"><Logo /> Mosaic Learning</p>
        <div className="lp-footer__row">
          <p className="meta">AI-made material should be checked by a teacher before it is used in class.</p>
          <nav aria-label="Footer"><Link href="/studio">Studio</Link> <Link href="/login">Sign in</Link></nav>
        </div>
      </div>
    </footer>
  );
}
