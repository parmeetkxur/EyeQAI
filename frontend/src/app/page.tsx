import Link from "next/link";
import {
  Activity,
  ArrowRight,
  Brain,
  Cpu,
  Eye,
  Gauge,
  ShieldCheck,
  Zap,
} from "lucide-react";

const FEATURES = [
  {
    icon: Eye,
    title: "Hybrid Eye-State Detection",
    description:
      "Combines Eye Aspect Ratio (EAR) geometry with a fine-tuned ResNet50 CNN for reliable open/closed eye classification.",
  },
  {
    icon: Brain,
    title: "3D Head Pose Estimation",
    description:
      "MediaPipe FaceMesh landmarks feed OpenCV solvePnP to compute real-time yaw angle and detect off-screen distraction.",
  },
  {
    icon: Zap,
    title: "Low-Latency WebSockets",
    description:
      "Browser-captured frames stream over binary WebSockets with single-in-flight backpressure and zero stale frame buildup.",
  },
  {
    icon: Gauge,
    title: "Smoothed Attention Scoring",
    description:
      "Consecutive-frame smoothing (6 frames) and exponential moving averages eliminate transient blink false positives.",
  },
  {
    icon: Activity,
    title: "Session-Isolated Analytics",
    description:
      "Every monitoring session runs its own isolated detector instance with independent state, event logs, and duration metrics.",
  },
  {
    icon: ShieldCheck,
    title: "Privacy-First Architecture",
    description:
      "Frames are processed in-memory and never persisted to disk or database—only aggregated metrics and state transitions are saved.",
  },
];

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Browser Capture",
    detail:
      "WebRTC getUserMedia() captures webcam video and downscales frames to 480×360 JPEG in-browser.",
  },
  {
    step: "02",
    title: "CV & Deep Learning",
    detail:
      "FastAPI decodes frames and runs MediaPipe FaceMesh, EAR/MAR math, solvePnP head yaw, and ResNet50 inference.",
  },
  {
    step: "03",
    title: "Live Telemetry & Alerts",
    detail:
      "Smoothed FOCUSED, DROWSY, or INATTENTIVE states and attention scores stream back over WebSockets in real time.",
  },
];

export default function LandingPage() {
  return (
    <div className="relative overflow-hidden">
      <section className="mx-auto max-w-7xl px-4 pb-20 pt-16 sm:px-6 lg:px-8 lg:pt-24">
        <div className="mx-auto max-w-3xl text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3.5 py-1 text-xs font-medium text-emerald-400">
            <Cpu className="h-3.5 w-3.5" />
            EyeQ 2.0 — Real-Time Computer Vision Platform
          </div>
          <h1 className="mt-6 text-4xl font-bold tracking-tight text-white sm:text-6xl">
            Stay sharp with{" "}
            <span className="bg-gradient-to-r from-emerald-400 to-cyan-400 bg-clip-text text-transparent">
              real-time attention
            </span>{" "}
            intelligence
          </h1>
          <p className="mt-6 text-lg leading-relaxed text-slate-400">
            EyeQ 2.0 pairs a ResNet50 CNN, MediaPipe FaceMesh, and OpenCV head-pose
            estimation with a modern Next.js + FastAPI WebSocket architecture to
            detect drowsiness and distraction as it happens.
          </p>
          <div className="mt-10 flex flex-wrap items-center justify-center gap-4">
            <Link
              href="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-6 py-3.5 text-sm font-semibold text-slate-950 shadow-lg shadow-emerald-500/20 transition hover:bg-emerald-400"
            >
              Start Live Monitoring
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              href="/analytics"
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-6 py-3.5 text-sm font-semibold text-slate-200 transition hover:border-slate-600 hover:bg-slate-800"
            >
              View Analytics
            </Link>
          </div>
        </div>
      </section>

      <section className="border-y border-slate-800/80 bg-slate-900/30 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl">
            <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
              How EyeQ 2.0 works
            </h2>
            <p className="mt-2 text-sm text-slate-400">
              Compute-intensive vision stays on Python while the browser handles
              camera access and live visualization.
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {PIPELINE_STEPS.map((item) => (
              <div
                key={item.step}
                className="rounded-2xl border border-slate-800 bg-slate-950/80 p-6"
              >
                <span className="font-mono text-xs font-semibold text-emerald-400">
                  STEP {item.step}
                </span>
                <h3 className="mt-2 text-lg font-semibold text-white">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {item.detail}
                </p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-4 py-20 sm:px-6 lg:px-8">
        <div className="max-w-2xl">
          <h2 className="text-2xl font-bold tracking-tight text-white sm:text-3xl">
            Engineered for production reliability
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Preserves the proven EyeQAI detection thresholds while scaling to
            isolated multi-user sessions.
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feat) => {
            const Icon = feat.icon;
            return (
              <div
                key={feat.title}
                className="rounded-2xl border border-slate-800 bg-slate-900/50 p-6 transition hover:border-slate-700"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400">
                  <Icon className="h-5 w-5" />
                </div>
                <h3 className="mt-4 text-base font-semibold text-white">
                  {feat.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {feat.description}
                </p>
              </div>
            );
          })}
        </div>
      </section>

      <section className="border-t border-slate-800/80 bg-slate-900/20 py-14">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="text-sm font-medium text-slate-400">
            Built with Next.js · TypeScript · Tailwind CSS · Recharts · FastAPI ·
            PyTorch ResNet50 · MediaPipe · OpenCV · MongoDB
          </div>
          <Link
            href="/dashboard"
            className="text-sm font-semibold text-emerald-400 hover:text-emerald-300"
          >
            Launch Monitor →
          </Link>
        </div>
      </section>
    </div>
  );
}
