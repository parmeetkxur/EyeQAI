import type { DetectionStatus } from "@/types/eyeq";

const STATUS_STYLES: Record<
  DetectionStatus,
  { bg: string; dot: string; text: string; label: string }
> = {
  FOCUSED: {
    bg: "bg-emerald-500/10 border-emerald-500/30",
    dot: "bg-emerald-400",
    text: "text-emerald-400",
    label: "Focused",
  },
  DROWSY: {
    bg: "bg-rose-500/10 border-rose-500/30",
    dot: "bg-rose-400 animate-pulse",
    text: "text-rose-400",
    label: "Drowsy",
  },
  INATTENTIVE: {
    bg: "bg-amber-500/10 border-amber-500/30",
    dot: "bg-amber-400 animate-pulse",
    text: "text-amber-400",
    label: "Inattentive",
  },
};

export function StatusBadge({ status }: { status: DetectionStatus }) {
  const style = STATUS_STYLES[status] || STATUS_STYLES.FOCUSED;
  return (
    <span
      className={`inline-flex items-center gap-2 rounded-full border px-3 py-1 text-xs font-semibold tracking-wide uppercase ${style.bg} ${style.text}`}
    >
      <span className={`h-2 w-2 rounded-full ${style.dot}`} />
      {style.label}
    </span>
  );
}
