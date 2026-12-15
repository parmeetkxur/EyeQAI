"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AlertCircle, BarChart3, Clock, Eye, Gauge, ShieldAlert } from "lucide-react";
import { api } from "@/services/api";
import type { SessionRecord } from "@/types/eyeq";

export default function AnalyticsPage() {
  const [sessions, setSessions] = useState<SessionRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    api
      .getSessionHistory()
      .then((res) => {
        if (active) setSessions(res.sessions);
      })
      .catch((err) => {
        if (active) {
          setNotice(
            err instanceof Error
              ? err.message
              : "Sign in or connect MongoDB to view persisted session history."
          );
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const totalSeconds = sessions.reduce((acc, s) => acc + s.duration_seconds, 0);
  const focusedSeconds = sessions.reduce((acc, s) => acc + s.focused_seconds, 0);
  const drowsySeconds = sessions.reduce((acc, s) => acc + s.drowsy_seconds, 0);
  const inattSeconds = sessions.reduce((acc, s) => acc + s.inattentive_seconds, 0);
  const avgScore =
    sessions.length > 0
      ? sessions.reduce((acc, s) => acc + s.avg_attention_score, 0) / sessions.length
      : 0;

  const chartData = sessions.slice(0, 14).reverse().map((s) => ({
    date: new Date(s.start_time).toLocaleDateString([], {
      month: "short",
      day: "numeric",
    }),
    score: Math.round(s.avg_attention_score),
    focusedMin: Number((s.focused_seconds / 60).toFixed(1)),
  }));

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">
          Analytics Dashboard
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Historical attention trends, focus duration, and session comparisons
        </p>
      </div>

      {notice && (
        <div className="flex items-center gap-2.5 rounded-xl border border-slate-800 bg-slate-900/70 px-4 py-3 text-sm text-slate-300">
          <AlertCircle className="h-4 w-4 text-amber-400" />
          <span>{notice}</span>
        </div>
      )}

      {/* KPI Row */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Clock className="h-3.5 w-3.5" /> Total Time
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {(totalSeconds / 60).toFixed(1)}m
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex items-center gap-2 text-xs text-emerald-400">
            <Eye className="h-3.5 w-3.5" /> Focused
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {(focusedSeconds / 60).toFixed(1)}m
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex items-center gap-2 text-xs text-rose-400">
            <ShieldAlert className="h-3.5 w-3.5" /> Drowsy
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {(drowsySeconds / 60).toFixed(1)}m
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex items-center gap-2 text-xs text-amber-400">
            <BarChart3 className="h-3.5 w-3.5" /> Inattentive
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {(inattSeconds / 60).toFixed(1)}m
          </div>
        </div>
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <Gauge className="h-3.5 w-3.5" /> Avg Score
          </div>
          <div className="mt-2 font-mono text-2xl font-bold text-white">
            {sessions.length > 0 ? avgScore.toFixed(1) : "—"}
          </div>
        </div>
      </div>

      {/* Chart */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">
          Session Attention Score Comparison
        </h2>
        <div className="h-64 w-full">
          {loading ? (
            <div className="flex h-full items-center justify-center text-sm text-slate-500">
              Loading analytics...
            </div>
          ) : chartData.length === 0 ? (
            <div className="flex h-full items-center justify-center rounded-xl border border-dashed border-slate-800 text-sm text-slate-500">
              No completed sessions recorded yet.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="date" tick={{ fill: "#64748b", fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fill: "#64748b", fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#1e293b",
                    borderRadius: "0.75rem",
                    color: "#f8fafc",
                  }}
                />
                <Bar dataKey="score" fill="#10b981" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* Session History Table */}
      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">Session History</h2>
        {sessions.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">
            Complete a monitoring session in the Live Monitor to see it here.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-800 text-xs text-slate-400">
                <tr>
                  <th className="pb-3 font-medium">Started</th>
                  <th className="pb-3 font-medium">Duration</th>
                  <th className="pb-3 font-medium">Avg Score</th>
                  <th className="pb-3 font-medium">Events</th>
                  <th className="pb-3 font-medium">Details</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {sessions.map((s) => (
                  <tr key={s.id} className="text-slate-300">
                    <td className="py-3 font-mono text-xs">
                      {new Date(s.start_time).toLocaleString()}
                    </td>
                    <td className="py-3 font-mono text-xs">
                      {s.duration_seconds.toFixed(0)}s
                    </td>
                    <td className="py-3 font-mono text-xs">
                      {s.avg_attention_score.toFixed(1)}
                    </td>
                    <td className="py-3 font-mono text-xs">{s.total_events}</td>
                    <td className="py-3">
                      <Link
                        href={`/sessions/${s.id}`}
                        className="text-xs font-semibold text-emerald-400 hover:text-emerald-300"
                      >
                        Inspect →
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
