# EyeQ 2.0 — Real-Time Attention & Drowsiness Intelligence

EyeQ 2.0 is a full-stack computer vision platform that detects **FOCUSED**, **DROWSY**, and **INATTENTIVE** user states in real time using a **ResNet50 CNN**, **MediaPipe FaceMesh**, **Eye Aspect Ratio (EAR)**, **Mouth Aspect Ratio (MAR)**, and **3D Head Pose (Yaw)** estimation.

---

## Architecture

```mermaid
flowchart LR
    Browser["Next.js Frontend<br/>(App Router, TypeScript, Tailwind, Recharts)"]
    Webcam["Browser getUserMedia()<br/>(Resized JPEG Frames)"]
    FastAPI["FastAPI Backend<br/>(REST + WebSockets)"]
    SessionMgr["SessionManager<br/>(Isolated DrowsinessDetector per session)"]
    Model["Shared Read-Only<br/>ResNet50 Weights"]
    Mongo["MongoDB<br/>(Users, Sessions, Events)"]

    Browser <-->|"REST (Auth, Sessions, Analytics)"| FastAPI
    Webcam -->|"WS Binary JPEG<br/>(Single In-Flight Frame)"| FastAPI
    FastAPI -->|"WS Live Metrics JSON"| Browser
    FastAPI --> SessionMgr
    SessionMgr --> Model
    FastAPI -->|"Persist Sessions &<br/>State Transitions"| Mongo
```

### Project Structure

```text
EyeQAI/
├── frontend/                  # Next.js (App Router, TypeScript, Tailwind, Recharts, Lucide)
├── backend/                   # FastAPI inference & session service (PyTorch, OpenCV, MediaPipe)
├── chrome-extension/          # Phase 6 API & WebSocket integration specification
├── app/                       # Legacy Flask application (retained for reference)
├── .github/workflows/ci.yml   # GitHub Actions CI (pytest + eslint + next build)
├── docker-compose.yml         # Local multi-container stack (MongoDB + Backend + Frontend)
└── .env.example               # Environment variable template
```

---

## Local Setup

### 1. Backend (FastAPI)

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
```

Set `MODEL_PATH` if `drowsy_model.pth` is not in `backend/models/` or `app/models/`, then start the server:

```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend (Next.js)

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:3000`.

### 3. Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

---

## Deployment

### Frontend → Vercel
1. Import the repository in Vercel and set **Root Directory** to `frontend`.
2. Configure environment variables:
   - `NEXT_PUBLIC_API_URL=https://<your-render-backend>.onrender.com`
   - `NEXT_PUBLIC_WS_URL=wss://<your-render-backend>.onrender.com`
3. Deploy (`npm run build`).

### Backend → Render (Docker)
1. Create a **Web Service** on Render pointing to `backend/Dockerfile` (Root Directory: `backend`).
2. Set environment variables:
   - `ENVIRONMENT=production`
   - `CORS_ORIGINS=https://<your-vercel-app>.vercel.app`
   - `MONGODB_URI=<your-mongodb-atlas-uri>`
   - `MONGODB_DB_NAME=eyeq`
   - `JWT_SECRET_KEY=<strong-random-secret>`
   - `MODEL_PATH=/app/models/drowsy_model.pth` (or mount/download weights at build/start)

---

## Testing

```bash
# Backend unit, WebSocket, session isolation, and auth/DB tests
cd backend
pytest tests -v

# Frontend lint & production build
cd frontend
npm run lint
npm run build
```

---

## Implemented Features & Known Limitations

### Implemented
- Isolated per-session `DrowsinessDetector` instances sharing read-only `ResNet50` weights.
- Browser `getUserMedia()` webcam capture with single-in-flight WebSocket frame backpressure.
- Preserved detection thresholds (`EAR_THRESHOLD = 0.22`, `YAW_THRESHOLD = 25.0`, `CONSEC_FRAMES = 6`) and internal `320×240` optimizations.
- Next.js App Router SaaS UI: Landing Page, Live Monitor Dashboard, Analytics Dashboard, Session Details, Settings, Login, and Register.
- MongoDB persistence for users, monitoring sessions, and state-transition events (no raw video stored).
- JWT authentication (`bcrypt` password hashing) and per-session ownership enforcement.

### Known Limitations
- **Model Weights**: `drowsy_model.pth` (~94 MB) is gitignored; if absent, the backend automatically falls back to EAR + Head-Pose mode.
- **Docker Verification**: Dockerfiles and `docker-compose.yml` are provided, though `docker` was not installed in the local Windows environment to run a container build locally.
- **Chrome Extension**: Phase 6 provides the integration contract in `chrome-extension/README.md` as a second-stage implementation.
