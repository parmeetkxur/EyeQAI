"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { ArrowLeft } from "lucide-react";
import { api } from "@/services/api";
import type { DetectionEvent, SessionRecord } from "@/types/eyeq";

export default function SessionDetailPage() {
  const params = useParams<{ id: string }>();
  const sessionId = params.id;

  const [session, setSession] = useState<SessionRecord | null>(null);
  const [events, setEvents] = useState<DetectionEvent[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!sessionId) return;
    api
      .getSessionDetail(sessionId)
      .then((res) => {
        setSession(res.session);
        setEvents(res.events);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Failed to load session");
      });
  }, [sessionId]);

  return (
    <div className="mx-auto max-w-5xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <Link
        href="/analytics"
        className="inline-flex items-center gap-1.5 text-sm text-slate-400 hover:text-white"
      >
        <ArrowLeft className="h-4 w-4" />
        Back to Analytics
      </Link>

      <h1 className="text-2xl font-bold text-white">
        Session Details <span className="font-mono text-base text-slate-500">#{sessionId}</span>
      </h1>

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 p-4 text-sm text-rose-300">
          {error}
        </div>
      )}

      {session && (
        <div className="grid gap-4 sm:grid-cols-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Duration</div>
            <div className="mt-1 font-mono text-xl font-bold text-white">
              {session.duration_seconds.toFixed(1)}s
            </div>
          </div>
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Avg Score</div>
            <div className="mt-1 font-mono text-xl font-bold text-emerald-400">
              {session.avg_attention_score.toFixed(1)}
            </div>
          </div>
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Focused Time</div>
            <div className="mt-1 font-mono text-xl font-bold text-white">
              {session.focused_seconds.toFixed(1)}s
            </div>
          </div>
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-4">
            <div className="text-xs text-slate-400">Drowsy Time</div>
            <div className="mt-1 font-mono text-xl font-bold text-rose-400">
              {session.drowsy_seconds.toFixed(1)}s
            </div>
          </div>
        </div>
      )}

      <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
        <h2 className="mb-4 text-sm font-semibold text-white">
          Detection Event History
        </h2>
        {events.length === 0 ? (
          <p className="py-8 text-center text-sm text-slate-500">
            No state transition events recorded for this session.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-800 text-slate-400">
                <tr>
                  <th className="pb-2">Time</th>
                  <th className="pb-2">Status</th>
                  <th className="pb-2">EAR</th>
                  <th className="pb-2">MAR</th>
                  <th className="pb-2">Yaw</th>
                  <th className="pb-2">Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70 text-slate-300">
                {events.map((ev, i) => (
                  <tr key={`${ev.timestamp}-${i}`}>
                    <td className="py-2 font-mono">{ev.time}</td>
                    <td className="py-2 font-semibold">{ev.status}</td>
                    <td className="py-2 font-mono">{ev.ear.toFixed(3)}</td>
                    <td className="py-2 font-mono">{ev.mar.toFixed(3)}</td>
                    <td className="py-2 font-mono">{ev.yaw.toFixed(1)}°</td>
                    <td className="py-2 font-mono">{ev.score}</td>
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
