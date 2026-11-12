import type { ButtonHTMLAttributes, ReactNode } from "react";
import type { LectureStatus } from "@/lib/api";

export function cx(...parts: (string | false | null | undefined)[]) {
  return parts.filter(Boolean).join(" ");
}

export function Card({ children, className, title, action, info }: {
  children: ReactNode; className?: string; title?: ReactNode; action?: ReactNode; info?: string;
}) {
  return (
    <section className={cx("rounded-[22px] border border-line bg-surface", className)}>
      {(title || action) && (
        <header className="flex items-center justify-between gap-3 px-6 pb-2 pt-5">
          <h2 className="flex items-center gap-2 text-[17px] font-semibold text-ink">
            {title}
            {info && <InfoDot label={info} />}
          </h2>
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function InfoDot({ label }: { label: string }) {
  return (
    <span title={label} aria-label={label} className="grid size-4 place-items-center rounded-full bg-[#c9cfda] text-[10px] font-bold text-white">i</span>
  );
}

type Tone = "neutral" | "accent" | "green" | "amber" | "red" | "blue";
const TONES: Record<Tone, string> = {
  neutral: "bg-surface-2 text-muted",
  accent: "bg-accent-soft text-accent-text",
  green: "bg-[#e7f7ec] text-[#1f8a4c]",
  amber: "bg-[#fdf3e1] text-[#b26b00]",
  red: "bg-[#fdecec] text-[#c42b2b]",
  blue: "bg-[#e6f4fb] text-[#0b7ab8]",
};

export function Badge({ tone = "neutral", children, dot }: { tone?: Tone; children: ReactNode; dot?: boolean }) {
  return (
    <span className={cx("inline-flex items-center gap-1.5 whitespace-nowrap rounded-md px-2 py-0.5 text-xs font-medium", TONES[tone])}>
      {dot && <span className="size-1.5 rounded-full bg-current" />}
      {children}
    </span>
  );
}

const STATUS: Record<LectureStatus, { tone: Tone; label: string }> = {
  transcribing: { tone: "blue", label: "Transcribing" },
  transcribed: { tone: "amber", label: "Needs review" },
  generating: { tone: "blue", label: "Generating" },
  ready: { tone: "green", label: "Ready" },
  failed: { tone: "red", label: "Failed" },
};

export function StatusBadge({ status }: { status: LectureStatus }) {
  const s = STATUS[status];
  return <Badge tone={s.tone} dot>{s.label}</Badge>;
}

export function QualityBadge({ flag }: { flag: "good" | "fair" | "poor" | null }) {
  if (!flag) return <span className="text-muted">—</span>;
  const tone: Tone = flag === "good" ? "green" : flag === "fair" ? "amber" : "red";
  return <Badge tone={tone}>{flag[0].toUpperCase() + flag.slice(1)}</Badge>;
}

export function Button({ variant = "primary", className, ...props }: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: "primary" | "secondary" | "danger" | "ghost";
}) {
  const styles = {
    primary: "bg-accent text-white hover:brightness-110 shadow-[0_6px_16px_-6px_rgba(20,120,230,0.6)]",
    secondary: "border border-line bg-surface text-ink hover:bg-surface-2",
    danger: "border border-[#f3caca] bg-surface text-[#c42b2b] hover:bg-[#fdecec]",
    ghost: "text-muted hover:text-ink hover:bg-surface-2",
  }[variant];
  return (
    <button
      {...props}
      className={cx(
        "inline-flex items-center justify-center gap-2 rounded-full px-4 py-2 text-sm font-medium transition",
        "focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-accent disabled:cursor-not-allowed disabled:opacity-50",
        styles, className,
      )}
    />
  );
}

export function Spinner({ className }: { className?: string }) {
  return <span className={cx("inline-block size-4 animate-spin rounded-full border-2 border-current border-r-transparent", className)} aria-hidden />;
}

export function ProgressBar({ value, indeterminate }: { value?: number; indeterminate?: boolean }) {
  return (
    <div className="h-2 w-full overflow-hidden rounded-full bg-surface-2" role="progressbar" aria-valuenow={value} aria-valuemin={0} aria-valuemax={100}>
      <div
        className={cx("h-full rounded-full bg-accent transition-all duration-500", indeterminate && "w-1/3 animate-pulse")}
        style={indeterminate ? undefined : { width: `${Math.max(3, value ?? 0)}%` }}
      />
    </div>
  );
}

/** The segmented meter from the reference: a row of small ticks, the first `value`% filled. */
export function SegmentMeter({ value, ticks = 12, tone = "amber" }: { value: number; ticks?: number; tone?: "amber" | "green" }) {
  const filled = Math.round((Math.max(0, Math.min(100, value)) / 100) * ticks);
  const on = tone === "green" ? "bg-data" : "bg-[#f5b72f]";
  return (
    <span className="flex items-center gap-[3px]" aria-hidden>
      {Array.from({ length: ticks }, (_, i) => (
        <span key={i} className={cx("h-3.5 w-[5px] rounded-[2px]", i < filled ? on : "bg-[#e6e9ef]")} />
      ))}
    </span>
  );
}

export function Alert({ tone = "amber", title, children }: { tone?: "amber" | "red" | "blue"; title: ReactNode; children?: ReactNode }) {
  const styles = {
    amber: "border-[#f6dfb0] bg-[#fef8ec] text-[#7a4b00]",
    red: "border-[#f3caca] bg-[#fdf1f1] text-[#8f1f1f]",
    blue: "border-[#cfe3fb] bg-[#eef6ff] text-[#0b4f9c]",
  }[tone];
  return (
    <div className={cx("rounded-2xl border px-4 py-3 text-sm", styles)} role={tone === "red" ? "alert" : "status"}>
      <p className="font-semibold">{title}</p>
      {children && <div className="mt-1 opacity-90">{children}</div>}
    </div>
  );
}

export function EmptyState({ title, children, action }: { title: string; children?: ReactNode; action?: ReactNode }) {
  return (
    <div className="flex flex-col items-center justify-center px-6 py-16 text-center">
      <div className="mb-4 grid size-12 place-items-center rounded-2xl bg-accent-soft text-accent">
        <svg viewBox="0 0 24 24" className="size-6" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden>
          <path d="M12 3a3 3 0 00-3 3v6a3 3 0 006 0V6a3 3 0 00-3-3zM5 11a7 7 0 0014 0M12 18v3" strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      </div>
      <h3 className="text-sm font-semibold">{title}</h3>
      {children && <p className="mt-1 max-w-sm text-sm text-muted">{children}</p>}
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export const inputClass =
  "w-full rounded-xl border border-line bg-surface px-3.5 py-2.5 text-sm text-ink placeholder:text-muted focus:border-accent focus:outline-none focus:ring-4 focus:ring-accent/10";

export function Field({ label, hint, children, htmlFor }: { label: string; hint?: string; children: ReactNode; htmlFor?: string }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={htmlFor} className="block text-sm font-medium text-ink">{label}</label>
      {children}
      {hint && <p className="text-xs text-muted">{hint}</p>}
    </div>
  );
}

/** Initials avatar in a soft colour picked from the name (the demo has no photos). */
export function Avatar({ name, size = 44 }: { name: string; size?: number }) {
  const palette = ["#dbeafe:#1d4ed8", "#dcfce7:#15803d", "#fef3c7:#b45309", "#fce7f3:#be185d", "#ede9fe:#6d28d9", "#e0f2fe:#0369a1"];
  const hash = [...name].reduce((a, c) => a + c.charCodeAt(0), 0);
  const [bg, fg] = palette[hash % palette.length].split(":");
  const initials = name.split(/\s+/).map((p) => p[0]).join("").slice(0, 2).toUpperCase();
  return (
    <span className="grid shrink-0 place-items-center rounded-full font-semibold"
      style={{ width: size, height: size, background: bg, color: fg, fontSize: size * 0.36 }} aria-hidden>
      {initials}
    </span>
  );
}
