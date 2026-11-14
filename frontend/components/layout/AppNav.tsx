"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const LINKS = [{ href: "/studio", label: "Studio" }, { href: "/lectures", label: "Lectures" }, { href: "/login", label: "Sign in" }];

export function AppNav() {
  const path = usePathname();
  return (
    <nav className="masthead-nav" aria-label="Main">
      {LINKS.map((l) => (
        <Link key={l.href} href={l.href} aria-current={path === l.href ? "page" : undefined}>{l.label}</Link>
      ))}
    </nav>
  );
}
