"use client";

import { useEffect, type ReactNode } from "react";
import { usePathname, useRouter } from "next/navigation";
import { Offline } from "@/components/ui/Offline";
import { PortalHeader } from "./PortalHeader";
import { homeFor, useSession } from "./session";

/** Keeps a page for one role: signed-out visitors go to sign-in, the other role goes to its own home. */
export function Gate({ role, children }: { role: "teacher" | "student"; children: ReactNode }) {
  const { user, status, leaving } = useSession();
  const router = useRouter();
  const path = usePathname();

  useEffect(() => {
    if (status === "signed-out" && !leaving) router.replace(`/login?next=${encodeURIComponent(path)}`);
    else if (user && user.role !== role) router.replace(homeFor(user.role));
  }, [status, user, leaving, role, path, router]);

  if (!user || user.role !== role) {
    return (
      <main id="main" className="container page" aria-busy="true" aria-label="Loading">
        <div className="skeleton" />
      </main>
    );
  }
  return <><PortalHeader /><Offline />{children}</>;
}
