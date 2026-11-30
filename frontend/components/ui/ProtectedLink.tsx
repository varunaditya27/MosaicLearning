"use client";

import Link, { useLinkStatus } from "next/link";
import type { ComponentProps } from "react";

function Wait() {
  const { pending } = useLinkStatus();
  return <span className="link-wait" role="status" data-pending={pending || undefined}>{pending ? "Opening…" : ""}</span>;
}

/**
 * A link to a page that needs sign-in. It is not pre-loaded: while signed out, the pre-load would be answered with a
 * redirect to the sign-in page, and Next.js would keep that answer and replay it after the person signs in.
 */
export function ProtectedLink({ children, ...rest }: Omit<ComponentProps<typeof Link>, "prefetch">) {
  return <Link {...rest} prefetch={false}>{children}<Wait /></Link>;
}
