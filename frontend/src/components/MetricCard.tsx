import type { LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string;
  sublabel: string;
  icon: LucideIcon;
  accent?: "default" | "emerald" | "amber" | "rose";
}

const ACCENT_MAP = {
  default: "text-slate-300 bg-slate-800/80",
  emerald: "text-emerald-400 bg-emerald-500/15",
  amber: "text-amber-400 bg-amber-500/15",
  rose: "text-rose-400 bg-rose-500/15",
};

export function MetricCard({
  label,
  value,
  sublabel,
  icon: Icon,
  accent = "default",
}: MetricCardProps) {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4 transition hover:border-slate-700">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium tracking-wider text-slate-400 uppercase">
          {label}
        </span>
        <span
          className={`flex h-7 w-7 items-center justify-center rounded-lg ${ACCENT_MAP[accent]}`}
        >
          <Icon className="h-3.5 w-3.5" />
        </span>
      </div>
      <div className="mt-2 font-mono text-2xl font-semibold text-white">
        {value}
      </div>
      <div className="mt-0.5 text-xs text-slate-500">{sublabel}</div>
    </div>
  );
}
