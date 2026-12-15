"use client";

import type { RefObject } from "react";
import { Camera, CameraOff, Play, Square, Video } from "lucide-react";

interface WebcamMonitorProps {
  videoRef: RefObject<HTMLVideoElement | null>;
  isCameraActive: boolean;
  isMonitoring: boolean;
  faceDetected: boolean;
  fps: number;
  cameraError: string | null;
  onStart: () => void;
  onStop: () => void;
}

export function WebcamMonitor({
  videoRef,
  isCameraActive,
  isMonitoring,
  faceDetected,
  fps,
  cameraError,
  onStart,
  onStop,
}: WebcamMonitorProps) {
  return (
    <div className="overflow-hidden rounded-2xl border border-slate-800 bg-slate-900/70">
      <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <span
            className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-0.5 text-xs font-semibold ${
              isMonitoring
                ? "bg-emerald-500/15 text-emerald-400"
                : "bg-slate-800 text-slate-400"
            }`}
          >
            <span
              className={`h-2 w-2 rounded-full ${
                isMonitoring ? "bg-emerald-400 animate-pulse" : "bg-slate-500"
              }`}
            />
            {isMonitoring ? "LIVE" : "IDLE"}
          </span>
          <span className="font-mono text-xs text-slate-400">
            {isMonitoring ? `${fps.toFixed(1)} FPS` : "— FPS"}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {!isMonitoring ? (
            <button
              type="button"
              onClick={onStart}
              className="inline-flex items-center gap-2 rounded-lg bg-emerald-500 px-4 py-2 text-xs font-semibold text-slate-950 transition hover:bg-emerald-400"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              Start Monitoring
            </button>
          ) : (
            <button
              type="button"
              onClick={onStop}
              className="inline-flex items-center gap-2 rounded-lg bg-rose-500 px-4 py-2 text-xs font-semibold text-white transition hover:bg-rose-400"
            >
              <Square className="h-3.5 w-3.5 fill-current" />
              Stop Session
            </button>
          )}
        </div>
      </div>

      <div className="relative aspect-video w-full bg-slate-950">
        <video
          ref={videoRef}
          muted
          playsInline
          className={`h-full w-full object-cover -scale-x-100 ${
            isCameraActive ? "opacity-100" : "opacity-0"
          }`}
        />

        {!isCameraActive && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-6 text-center">
            <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-slate-900 text-slate-400 ring-1 ring-slate-800">
              {cameraError ? (
                <CameraOff className="h-7 w-7 text-rose-400" />
              ) : (
                <Video className="h-7 w-7" />
              )}
            </div>
            <div className="max-w-sm">
              <p className="text-sm font-medium text-slate-200">
                {cameraError
                  ? "Camera Access Blocked"
                  : "Webcam is off"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {cameraError ||
                  "Click Start Monitoring to grant browser camera access and stream frames to the EyeQ 2.0 inference engine."}
              </p>
            </div>
          </div>
        )}

        {isMonitoring && isCameraActive && !faceDetected && (
          <div className="pointer-events-none absolute inset-0 flex items-center justify-center bg-slate-950/55 backdrop-blur-[2px]">
            <div className="flex items-center gap-2 rounded-xl border border-amber-500/40 bg-slate-900/90 px-4 py-2 text-xs font-medium text-amber-300">
              <Camera className="h-4 w-4" />
              No face detected — position yourself in frame
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
