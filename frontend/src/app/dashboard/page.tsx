"use client";

import {
  AlertTriangle,
  Compass,
  Eye,
  Gauge,
  ScanFace,
  Smile,
  Wifi,
  WifiOff,
} from "lucide-react";
import { LiveAttentionChart } from "@/components/LiveAttentionChart";
import { MetricCard } from "@/components/MetricCard";
import { StatusBadge } from "@/components/StatusBadge";
import { WebcamMonitor } from "@/components/WebcamMonitor";
import { useDetectionSession } from "@/hooks/useDetectionSession";
import { useWebcam } from "@/hooks/useWebcam";

export default function DashboardPage() {
  const {
    videoRef,
    isCameraActive,
    cameraError,
    startCamera,
    stopCamera,
    captureFrameBlob,
  } = useWebcam();

  const {
    sessionId,
    isConnected,
    isMonitoring,
    metrics,
    timeline,
    events,
    summary,
    error,
    startMonitoring,
    stopMonitoring,
  } = useDetectionSession({ captureFrameBlob });

  const handleStart = async () => {
    const ok = await startCamera();
    if (ok) {
      await startMonitoring();
    }
  };

  const handleStop = async () => {
    await stopMonitoring();
    stopCamera();
  };

  const showAlert =
    isMonitoring &&
    (metrics.status === "DROWSY" || metrics.status === "INATTENTIVE");

  return (
    <div className="mx-auto max-w-7xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-white">
            Live Attention Monitor
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Real-time webcam inference via FastAPI WebSockets
            {sessionId ? ` · Session ${sessionId.slice(0, 8)}` : ""}
          </p>
        </div>

        <div className="flex items-center gap-3">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium ${
              isConnected
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-400"
                : "border-slate-800 bg-slate-900 text-slate-400"
            }`}
          >
            {isConnected ? (
              <Wifi className="h-3.5 w-3.5" />
            ) : (
              <WifiOff className="h-3.5 w-3.5" />
            )}
            {isConnected ? "WS Connected" : "WS Disconnected"}
          </span>
          <StatusBadge status={metrics.status} />
        </div>
      </div>

      {/* Alert Banner */}
      {showAlert && (
        <div
          className={`flex items-center gap-3 rounded-2xl border px-4 py-3 text-sm font-medium ${
            metrics.status === "DROWSY"
              ? "border-rose-500/40 bg-rose-500/10 text-rose-300"
              : "border-amber-500/40 bg-amber-500/10 text-amber-300"
          }`}
        >
          <AlertTriangle className="h-5 w-5 shrink-0" />
          <span>
            {metrics.status === "DROWSY"
              ? "Drowsiness detected — prolonged eye closure observed. Consider taking a short break."
              : "Inattentive state detected — head turned away from screen."}
          </span>
        </div>
      )}

      {error && (
        <div className="rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
          {error}
        </div>
      )}

      {/* Main Grid */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-7">
          <WebcamMonitor
            videoRef={videoRef}
            isCameraActive={isCameraActive}
            isMonitoring={isMonitoring}
            faceDetected={metrics.face_detected}
            fps={metrics.fps}
            cameraError={cameraError}
            onStart={handleStart}
            onStop={handleStop}
          />
        </div>

        <div className="space-y-4 lg:col-span-5">
          {/* Attention Score Card */}
          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5">
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium tracking-wider text-slate-400 uppercase">
                Attention Score
              </span>
              <span className="font-mono text-xs text-slate-400">
                Face: {metrics.face_detected ? "Detected" : "None"}
              </span>
            </div>
            <div className="mt-3 flex items-baseline gap-2">
              <span className="font-mono text-4xl font-bold text-white">
                {metrics.attention_score}
              </span>
              <span className="text-sm text-slate-500">/ 100</span>
            </div>
            <div className="mt-3 h-2.5 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className={`h-full transition-all duration-200 ${
                  metrics.attention_score >= 75
                    ? "bg-emerald-500"
                    : metrics.attention_score >= 45
                    ? "bg-amber-500"
                    : "bg-rose-500"
                }`}
                style={{ width: `${Math.max(0, Math.min(100, metrics.attention_score))}%` }}
              />
            </div>
          </div>

          {/* 6-Card Metrics Grid */}
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-2">
            <MetricCard
              label="EAR"
              value={metrics.face_detected ? metrics.ear.toFixed(3) : "—"}
              sublabel="Eye Aspect Ratio"
              icon={Eye}
              accent={metrics.ear > 0 && metrics.ear < 0.22 ? "rose" : "emerald"}
            />
            <MetricCard
              label="MAR"
              value={metrics.face_detected ? metrics.mar.toFixed(3) : "—"}
              sublabel="Mouth Aspect Ratio"
              icon={Smile}
            />
            <MetricCard
              label="Yaw Angle"
              value={metrics.face_detected ? `${metrics.yaw.toFixed(1)}°` : "—"}
              sublabel={`Head: ${metrics.head_direction}`}
              icon={Compass}
              accent={Math.abs(metrics.yaw) > 25 ? "amber" : "default"}
            />
            <MetricCard
              label="Eye State"
              value={metrics.eye_state.toUpperCase()}
              sublabel={`CNN conf: ${(metrics.eye_conf * 100).toFixed(0)}%`}
              icon={ScanFace}
            />
          </div>
        </div>
      </div>

      {/* Live Chart + Event Log */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Gauge className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-semibold text-white">
                Live Attention Timeline
              </h2>
            </div>
            <span className="text-xs text-slate-500">Last 60 updates</span>
          </div>
          <LiveAttentionChart data={timeline} />
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">
              State Transitions
            </h2>
            <span className="font-mono text-xs text-slate-400">
              {events.length} events
            </span>
          </div>

          {summary && (
            <div className="mb-4 rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-3 text-xs text-slate-300">
              Session ended · Duration {summary.duration_seconds}s · Avg score{" "}
              <span className="font-mono font-semibold text-emerald-400">
                {summary.avg_score}
              </span>
            </div>
          )}

          <div className="max-h-60 overflow-y-auto">
            {events.length === 0 ? (
              <p className="py-10 text-center text-xs text-slate-500">
                No state transitions recorded in this session yet.
              </p>
            ) : (
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-800 text-slate-400">
                  <tr>
                    <th className="pb-2 font-medium">Time</th>
                    <th className="pb-2 font-medium">Status</th>
                    <th className="pb-2 font-medium">EAR</th>
                    <th className="pb-2 font-medium">Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {[...events].reverse().map((ev, idx) => (
                    <tr key={`${ev.timestamp}-${idx}`} className="text-slate-300">
                      <td className="py-2 font-mono">{ev.time}</td>
                      <td className="py-2 font-semibold">{ev.status}</td>
                      <td className="py-2 font-mono">{ev.ear.toFixed(3)}</td>
                      <td className="py-2 font-mono">{ev.score}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
