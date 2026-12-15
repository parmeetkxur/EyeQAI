"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/services/api";
import type {
  AttentionPoint,
  DetectionEvent,
  DetectionMetrics,
  SessionSummary,
} from "@/types/eyeq";

const MAX_TIMELINE_POINTS = 60;

const INITIAL_METRICS: DetectionMetrics = {
  status: "FOCUSED",
  ear: 0,
  mar: 0,
  yaw: 0,
  head_direction: "CENTER",
  eye_state: "unknown",
  eye_conf: 0,
  attention_score: 100,
  face_detected: false,
  fps: 0,
  timestamp: 0,
};

interface UseDetectionSessionOptions {
  captureFrameBlob: () => Promise<Blob | null>;
  targetFps?: number;
}

export function useDetectionSession({
  captureFrameBlob,
  targetFps = 12,
}: UseDetectionSessionOptions) {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isConnected, setIsConnected] = useState(false);
  const [isMonitoring, setIsMonitoring] = useState(false);
  const [metrics, setMetrics] = useState<DetectionMetrics>(INITIAL_METRICS);
  const [timeline, setTimeline] = useState<AttentionPoint[]>([]);
  const [events, setEvents] = useState<DetectionEvent[]>([]);
  const [summary, setSummary] = useState<SessionSummary | null>(null);
  const [error, setError] = useState<string | null>(null);

  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const inFlightRef = useRef(false);
  const sessionIdRef = useRef<string | null>(null);
  const lastStatusRef = useRef<string>("FOCUSED");

  const cleanupTransport = useCallback(() => {
    if (timerRef.current) {
      clearInterval(timerRef.current);
      timerRef.current = null;
    }
    if (wsRef.current) {
      wsRef.current.close();
      wsRef.current = null;
    }
    inFlightRef.current = false;
    setIsConnected(false);
    setIsMonitoring(false);
  }, []);

  const stopMonitoring = useCallback(async () => {
    const activeId = sessionIdRef.current;
    cleanupTransport();
    sessionIdRef.current = null;
    setSessionId(null);

    if (activeId) {
      try {
        const res = await api.stopSession(activeId);
        setSummary(res.summary);
      } catch {
        // Session may already be closed
      }
    }
  }, [cleanupTransport]);

  const startMonitoring = useCallback(async () => {
    setError(null);
    setSummary(null);
    setEvents([]);
    setTimeline([]);
    lastStatusRef.current = "FOCUSED";

    try {
      const created = await api.createSession();
      sessionIdRef.current = created.session_id;
      setSessionId(created.session_id);

      const wsUrl = api.getMonitorWsUrl(created.session_id);
      const ws = new WebSocket(wsUrl);
      ws.binaryType = "arraybuffer";
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
        setIsMonitoring(true);

        const intervalMs = Math.max(50, Math.round(1000 / targetFps));
        timerRef.current = setInterval(async () => {
          if (
            !wsRef.current ||
            wsRef.current.readyState !== WebSocket.OPEN ||
            inFlightRef.current
          ) {
            return;
          }
          const blob = await captureFrameBlob();
          if (!blob || !wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
            return;
          }
          inFlightRef.current = true;
          try {
            const buffer = await blob.arrayBuffer();
            wsRef.current.send(buffer);
          } catch {
            inFlightRef.current = false;
          }
        }, intervalMs);
      };

      ws.onmessage = (event) => {
        inFlightRef.current = false;
        try {
          const payload = JSON.parse(event.data as string) as {
            type: string;
            data?: DetectionMetrics;
            detail?: string;
          };

          if (payload.type === "metrics" && payload.data) {
            const m = payload.data;
            setMetrics(m);

            const label = new Date(m.timestamp * 1000).toLocaleTimeString([], {
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            });

            setTimeline((prev) => [
              ...prev.slice(-(MAX_TIMELINE_POINTS - 1)),
              {
                timeLabel: label,
                score: m.attention_score,
                status: m.status,
              },
            ]);

            if (m.status !== lastStatusRef.current && sessionIdRef.current) {
              lastStatusRef.current = m.status;
              api
                .getSessionLogs(sessionIdRef.current, 50)
                .then((res) => setEvents(res.events))
                .catch(() => {});
            }
          } else if (payload.type === "error" && payload.detail) {
            setError(payload.detail);
          }
        } catch {
          // ignore malformed frames
        }
      };

      ws.onerror = () => {
        inFlightRef.current = false;
        setError("WebSocket connection error. Ensure the FastAPI backend is running.");
      };

      ws.onclose = () => {
        cleanupTransport();
      };

      return true;
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Failed to start monitoring session."
      );
      cleanupTransport();
      return false;
    }
  }, [captureFrameBlob, cleanupTransport, targetFps]);

  useEffect(() => {
    return () => {
      if (sessionIdRef.current) {
        void stopMonitoring();
      } else {
        cleanupTransport();
      }
    };
  }, [cleanupTransport, stopMonitoring]);

  return {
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
  };
}
