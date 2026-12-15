# EyeQ 2.0 — Chrome Extension Integration Contract (Stage 2)

This directory is reserved for the second-stage **EyeQ Chrome Extension**. The FastAPI backend is already designed to serve both the Next.js web application and a future browser extension using the same isolated session and authentication endpoints.

---

## 1. Authentication Flow

1. User signs in from the extension popup via:
   - `POST /api/v1/auth/login` with `{ "email": "...", "password": "..." }`
2. Store the returned `access_token` securely in `chrome.storage.local` (never hardcode credentials).
3. Include `Authorization: Bearer <access_token>` on all REST calls.

---

## 2. Monitoring Session Lifecycle

1. **Start Study Session** (requires explicit user click & webcam permission):
   - `POST /api/v1/sessions` → returns `{ "session_id", "created_at", "ws_path" }`.
2. **Stream Webcam Frames**:
   - Open WebSocket to `wss://<API_HOST>/api/v1/ws/monitor/{session_id}?token=<access_token>`.
   - Capture resized JPEG frames (`480×360`, quality `0.7`) in an extension page/offscreen document after explicit `getUserMedia({ video: true })` consent.
   - Send one binary JPEG frame at a time; wait for the `{"type": "metrics", "data": ...}` response before sending the next frame.
3. **Attention Alerts**:
   - Trigger `chrome.notifications.create()` when `data.status` transitions to `"DROWSY"` or `"INATTENTIVE"` (debounced so alerts do not spam).
4. **Stop & Persist Session**:
   - `DELETE /api/v1/sessions/{session_id}` → returns `SessionStopResponse` with duration, average attention score, and state durations, and persists the record to MongoDB under the user's EyeQ account.

---

## 3. CORS & Privacy Boundaries

- Add `chrome-extension://<EXTENSION_ID>` to `CORS_ORIGINS` in the backend environment configuration.
- **Strict Privacy Rules**:
  - Never capture browser tabs, URLs, or browsing history.
  - Never activate the webcam without explicit user action and permission.
  - Never store raw frames; only aggregated session metrics and state transitions are persisted.
