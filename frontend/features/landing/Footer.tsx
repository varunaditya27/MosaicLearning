import Link from "next/link";
import { Brand } from "@/components/brand/Brand";

export function Footer() {
  return (
    <footer className="lp-footer">
      <div className="container lp-footer__row">
        <Brand />
        <p className="meta">See how it all fits together.</p>
        <Link href="/studio">Studio</Link>
      </div>
      <div className="container">
        <p className="meta lp-footer__note">AI-made material should be checked by a teacher before it is used in class.</p>
      </div>
    </footer>
  );
}
