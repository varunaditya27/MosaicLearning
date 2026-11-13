"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Suspense, useState, type ReactNode } from "react";
import { api } from "@/lib/api";
import { usePoll } from "@/hooks/usePoll";
import { Avatar, cx } from "./ui";

const ICONS = {
  dashboard: "M4 13h6V4H4v9zm0 7h6v-5H4v5zm10 0h6v-9h-6v9zm0-16v5h6V4h-6z",
  lectures: "M12 3a3 3 0 00-3 3v6a3 3 0 006 0V6a3 3 0 00-3-3zM5 11a7 7 0 0014 0M12 18v3",
  plus: "M12 5v14M5 12h14",
  chevron: "M6 9l6 6 6-6",
};

function Icon({ d, className }: { d: string; className?: string }) {
  return (
    <svg viewBox="0 0 24 24" className={cx("size-5 shrink-0", className)} fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
      <path d={d} strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function Logo({ compact }: { compact?: boolean }) {
  return (
    <span className="flex items-center gap-2.5">
      <span className="grid size-8 grid-cols-2 gap-[3px] rounded-[10px] bg-gradient-to-br from-[#3aa0ff] to-[#1167d8] p-[7px]" aria-hidden>
        <span className="rounded-[2px] bg-white" />
        <span className="rounded-[2px] bg-white/55" />
        <span className="rounded-[2px] bg-white/55" />
        <span className="rounded-[2px] bg-white" />
      </span>
      {!compact && <span className="text-[19px] font-semibold tracking-tight text-white">Mosaic</span>}
    </span>
  );
}

function Health({ collapsed }: { collapsed: boolean }) {
  const { data, error } = usePoll((s) => api.health(s), { intervalMs: 10000 });
  const loading = !data && !error;
  const items = [
    { label: "Transcription", ok: !error && data?.transcription_service },
    { label: "Content engine", ok: !error && data?.content_engine },
  ];
  return (
    <div className="space-y-1" aria-live="polite">
      {!collapsed && <p className="px-3 pb-1 text-[11px] font-semibold uppercase tracking-wider text-white/35">Services</p>}
      {items.map((i) => (
        <div key={i.label} className="flex items-center gap-3 rounded-xl px-3 py-2 text-[15px] text-white/70"
          title={`${i.label}: ${loading ? "checking" : i.ok ? "reachable" : "not reachable"}`}>
          <span className="grid size-5 place-items-center">
            <span className={cx("size-2.5 rounded-full ring-4", loading ? "bg-white/30 ring-white/5" : i.ok ? "bg-[#34c06a] ring-[#34c06a]/15" : "bg-[#ef4444] ring-[#ef4444]/15")} />
          </span>
          {!collapsed && <span>{i.label}</span>}
        </div>
      ))}
    </div>
  );
}

function Sidebar({ pathname }: { pathname: string | null }) {
  const [collapsed, setCollapsed] = useState(false);
  const [open, setOpen] = useState(true);
  const { data } = usePoll((s) => api.listLectures(s), { intervalMs: 5000 });
  const recent = data?.items.slice(0, 4) ?? [];
  const onLecture = pathname?.startsWith("/lectures/") && pathname !== "/lectures/new";

  const item = (active: boolean) =>
    cx("flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] transition",
      active ? "bg-navy-2 font-medium text-white" : "text-white/70 hover:bg-white/5 hover:text-white");

  return (
    <aside className={cx("relative hidden shrink-0 flex-col bg-navy py-6 transition-[width] duration-200 md:flex", collapsed ? "w-[84px] px-3" : "w-[260px] px-5")}>
      <button onClick={() => setCollapsed((c) => !c)} aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
        className="absolute -right-3.5 top-9 z-10 grid size-7 place-items-center rounded-full border-2 border-white bg-navy text-white shadow">
        <Icon d={collapsed ? "M9 6l6 6-6 6" : "M15 6l-6 6 6 6"} className="size-3.5" />
      </button>

      <Link href="/" className={cx("mb-10", collapsed ? "px-2" : "px-3")}><Logo compact={collapsed} /></Link>

      <nav className="space-y-1.5" aria-label="Main">
        <Link href="/" className={item(pathname === "/")} aria-current={pathname === "/" ? "page" : undefined}>
          <Icon d={ICONS.dashboard} />{!collapsed && "Dashboard"}
        </Link>

        <button className={item(!!onLecture)} onClick={() => setOpen((o) => !o)} aria-expanded={open}>
          <Icon d={ICONS.lectures} />
          {!collapsed && <><span className="flex-1 text-left">Lectures</span><Icon d={ICONS.chevron} className={cx("size-4 opacity-60 transition", open && "rotate-180")} /></>}
        </button>
        {open && !collapsed && (
          <div className="space-y-0.5 pb-1 pl-11">
            {recent.length === 0 && <p className="py-2 text-sm text-white/40">No lectures yet</p>}
            {recent.map((l) => {
              const active = pathname === `/lectures/${l.id}`;
              return (
                <Link key={l.id} href={`/lectures/${l.id}`} title={l.title}
                  className={cx("block truncate rounded-lg py-2 text-sm transition", active ? "font-medium text-white" : "text-white/55 hover:text-white")}>
                  {l.title}
                </Link>
              );
            })}
          </div>
        )}

        <Link href="/lectures/new" className={item(pathname === "/lectures/new")} aria-current={pathname === "/lectures/new" ? "page" : undefined}>
          <Icon d={ICONS.plus} />{!collapsed && "New lecture"}
        </Link>
      </nav>

      <div className="mt-10"><Health collapsed={collapsed} /></div>

      <div className={cx("mt-auto flex items-center gap-3 pt-6", !collapsed && "px-1")}>
        <Avatar name="Demo Teacher" size={42} />
        {!collapsed && (
          <div className="min-w-0">
            <p className="truncate text-[15px] font-medium text-white">Demo Teacher</p>
            <p className="truncate text-xs text-white/50">Fictional account · dev only</p>
          </div>
        )}
      </div>
    </aside>
  );
}

function ActiveSidebar() {
  return <Sidebar pathname={usePathname()} />;
}

function MobileBar() {
  return (
    <header className="flex items-center justify-between gap-3 bg-navy px-4 py-3 md:hidden">
      <Link href="/"><Logo /></Link>
      <nav className="flex gap-1 text-sm" aria-label="Main">
        <Link href="/" className="whitespace-nowrap rounded-full px-3 py-1.5 text-white/80 hover:bg-white/10">Dashboard</Link>
        <Link href="/lectures/new" className="whitespace-nowrap rounded-full bg-accent px-3 py-1.5 font-medium text-white">New</Link>
      </nav>
    </header>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  return (
    <div className="min-h-screen md:p-6 lg:p-8">
      <div className="mx-auto flex min-h-screen max-w-[1440px] overflow-hidden bg-surface shadow-[0_30px_80px_-30px_rgba(10,60,140,0.45)] md:min-h-[calc(100vh-3rem)] md:rounded-[32px] md:ring-8 md:ring-white/40 lg:min-h-[calc(100vh-4rem)]">
        <Suspense fallback={<Sidebar pathname={null} />}><ActiveSidebar /></Suspense>
        <div className="flex min-w-0 flex-1 flex-col">
          <MobileBar />
          <main className="w-full flex-1 px-4 py-6 md:px-10 md:py-8">{children}</main>
        </div>
      </div>
    </div>
  );
}
