export type DetectionStatus = "FOCUSED" | "DROWSY" | "INATTENTIVE";
export type HeadDirection = "LEFT" | "CENTER" | "RIGHT";

export interface DetectionMetrics {
  session_id?: string | null;
  status: DetectionStatus;
  ear: number;
  mar: number;
  yaw: number;
  head_direction: HeadDirection;
  eye_state: string;
  eye_conf: number;
  attention_score: number;
  face_detected: boolean;
  fps: number;
  timestamp: number;
}

export interface DetectionEvent {
  time: string;
  timestamp: number;
  status: DetectionStatus;
  ear: number;
  mar: number;
  yaw: number;
  score: number;
}

export interface SessionSummary {
  focused: number;
  drowsy: number;
  inattentive: number;
  total: number;
  avg_score: number;
  focused_seconds: number;
  drowsy_seconds: number;
  inattentive_seconds: number;
  duration_seconds: number;
}

export interface SessionCreateResponse {
  session_id: string;
  created_at: number;
  ws_path: string;
}

export interface SessionStopResponse {
  session_id: string;
  stopped: boolean;
  summary: SessionSummary;
}

export interface LogsResponse {
  events: DetectionEvent[];
  total: number;
}

export interface HealthStatus {
  status: string;
  version: string;
  model_loaded: boolean;
  device: string;
  active_sessions: number;
  uptime: number;
}

export interface AttentionPoint {
  timeLabel: string;
  score: number;
  status: DetectionStatus;
}

export interface UserPreferences {
  theme: "dark" | "light";
  captureFps: number;
  frameWidth: number;
  soundAlerts: boolean;
  persistSessions: boolean;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  created_at: string;
  preferences: UserPreferences;
}

export interface SessionRecord {
  id: string;
  user_id?: string;
  start_time: string;
  end_time?: string | null;
  duration_seconds: number;
  avg_attention_score: number;
  focused_seconds: number;
  drowsy_seconds: number;
  inattentive_seconds: number;
  total_events: number;
}
