"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Masthead } from "@/components/layout/Masthead";
import { Button } from "@/components/ui/Button";
import { useSession } from "./session";

const LINKS = {
  teacher: [{ href: "/teacher", label: "Classes" }, { href: "/teacher/reviews", label: "Reviews" }, { href: "/studio", label: "Studio" }, { href: "/lectures", label: "Lectures" }, { href: "/teacher/curriculum", label: "Curriculum" }],
  student: [{ href: "/student", label: "My classes" }, { href: "/student/learn", label: "Learn" }, { href: "/student/ask", label: "Ask Mira" }],
};

export function PortalHeader() {
  const { user, logout } = useSession();
  const path = usePathname();
  const router = useRouter();
  if (!user) return null;
  const links = LINKS[user.role];
  // The link whose address is the longest prefix of this page is the current one.
  const current = links.filter((l) => path === l.href || path.startsWith(`${l.href}/`)).sort((a, b) => b.href.length - a.href.length)[0];

  return (
    <Masthead className={user.role === "teacher" ? "masthead--tabs" : undefined}>
      <nav className="masthead-nav" aria-label="Main">
        {links.map((l) => <Link key={l.href} href={l.href} aria-current={l === current ? "page" : undefined}>{l.label}</Link>)}
      </nav>
      <span className="who meta">{user.display_name}</span>
      <Button small onClick={() => void logout().then(() => router.replace("/login?signedout=1"))}>Sign out</Button>
    </Masthead>
  );
}

