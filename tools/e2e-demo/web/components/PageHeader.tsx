import Link from "next/link";
import type { ReactNode } from "react";

/** Breadcrumb row with actions on the right, as in the reference layout. */
export function PageHeader({ crumbs, actions }: { crumbs: { label: string; href?: string }[]; actions?: ReactNode }) {
  return (
    <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
      <nav aria-label="Breadcrumb" className="min-w-0">
        <ol className="flex flex-wrap items-center gap-2 text-[15px]">
          {crumbs.map((c, i) => {
            const last = i === crumbs.length - 1;
            return (
              <li key={i} className="flex min-w-0 items-center gap-2">
                {c.href && !last ? (
                  <Link href={c.href} className="text-muted hover:text-ink">{c.label}</Link>
                ) : (
                  <span className={last ? "truncate font-medium text-ink" : "text-muted"} aria-current={last ? "page" : undefined}>{c.label}</span>
                )}
                {!last && <span className="text-[#b8c0cc]" aria-hidden>›</span>}
              </li>
            );
          })}
        </ol>
      </nav>
      {actions && <div className="flex shrink-0 items-center gap-2">{actions}</div>}
    </div>
  );
}

export function IconButton({ label, onClick, children }: { label: string; onClick?: () => void; children: ReactNode }) {
  return (
    <button onClick={onClick} aria-label={label} title={label}
      className="grid size-11 place-items-center rounded-full border border-line bg-surface text-ink transition hover:bg-surface-2">
      {children}
    </button>
  );
}
