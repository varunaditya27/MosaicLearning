"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Glyph, type GlyphName } from "@/components/brand/Glyph";
import { Masthead } from "@/components/layout/Masthead";
import { AccountMenu } from "./AccountMenu";
import { useSession } from "./session";

const LINKS: Record<"teacher" | "student", { href: string; label: string; glyph: GlyphName }[]> = {
  teacher: [
    { href: "/teacher", label: "Classes", glyph: "school" },
    { href: "/teacher/reviews", label: "Reviews", glyph: "check" },
    { href: "/studio", label: "Studio", glyph: "slides" },
    { href: "/lectures", label: "Lectures", glyph: "mic" },
    { href: "/teacher/curriculum", label: "Curriculum", glyph: "compass" },
  ],
  student: [
    { href: "/student", label: "My classes", glyph: "school" },
    { href: "/student/learn", label: "Learn", glyph: "compass" },
    { href: "/student/ask", label: "Ask Mira", glyph: "chat" },
  ],
};

export function PortalHeader() {
  const { user } = useSession();
  const path = usePathname();
  if (!user) return null;
  const links = LINKS[user.role];
  // The link whose address is the longest prefix of this page is the current one.
  const current = links.filter((l) => path === l.href || path.startsWith(`${l.href}/`)).sort((a, b) => b.href.length - a.href.length)[0];

  return (
    <Masthead className="masthead--tabs">
      <nav className="masthead-nav" aria-label="Main">
        {links.map((l) => (
          <Link key={l.href} href={l.href} aria-current={l === current ? "page" : undefined}>
            <Glyph name={l.glyph} /> <span>{l.label}</span>
          </Link>
        ))}
      </nav>
      <AccountMenu user={user} />
    </Masthead>
  );
}
