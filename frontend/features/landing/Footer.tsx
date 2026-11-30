import Link from "next/link";
import { ProtectedLink } from "@/components/ui/ProtectedLink";

export function Footer() {
  return (
    <footer className="lp-footer">
      <div className="container">
        <div className="lp-footer__row">
          <p className="meta">AI-made material should be checked by a teacher before it is used in class.</p>
          <nav aria-label="Footer"><ProtectedLink href="/studio">Studio</ProtectedLink> <Link href="/login">Sign in</Link></nav>
        </div>
      </div>
    </footer>
  );
}
