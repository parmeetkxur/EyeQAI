"use client";

import { useState } from "react";
import { Check, Shield, Sliders } from "lucide-react";
import { useTheme } from "@/hooks/useTheme";

export default function SettingsPage() {
  const { theme, toggleTheme } = useTheme();
  const [captureFps, setCaptureFps] = useState(12);
  const [frameWidth, setFrameWidth] = useState(480);
  const [persistSessions, setPersistSessions] = useState(true);
  const [saved, setSaved] = useState(false);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    localStorage.setItem(
      "eyeq-preferences",
      JSON.stringify({ theme, captureFps, frameWidth, persistSessions })
    );
    setSaved(true);
    setTimeout(() => setSaved(false), 2000);
  };

  return (
    <div className="mx-auto max-w-3xl space-y-6 px-4 py-8 sm:px-6 lg:px-8">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-white">Settings</h1>
        <p className="mt-1 text-sm text-slate-400">
          Configure camera streaming, theme, and privacy preferences
        </p>
      </div>

      <form
        onSubmit={handleSave}
        className="space-y-6 rounded-2xl border border-slate-800 bg-slate-900/70 p-6"
      >
        <div className="flex items-center justify-between border-b border-slate-800 pb-4">
          <div>
            <h2 className="text-sm font-semibold text-white">Appearance</h2>
            <p className="text-xs text-slate-400">Switch between dark and light theme</p>
          </div>
          <button
            type="button"
            onClick={toggleTheme}
            className="rounded-lg border border-slate-700 bg-slate-800 px-3.5 py-2 text-xs font-medium text-white hover:bg-slate-700"
          >
            Current: {theme === "dark" ? "Dark" : "Light"}
          </button>
        </div>

        <div className="space-y-4 border-b border-slate-800 pb-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Sliders className="h-4 w-4 text-emerald-400" />
            Camera & Streaming
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <label className="block text-xs text-slate-400">
              Target Upload FPS ({captureFps} fps)
              <input
                type="range"
                min={5}
                max={20}
                value={captureFps}
                onChange={(e) => setCaptureFps(Number(e.target.value))}
                className="mt-2 w-full accent-emerald-500"
              />
            </label>

            <label className="block text-xs text-slate-400">
              Frame Capture Width
              <select
                value={frameWidth}
                onChange={(e) => setFrameWidth(Number(e.target.value))}
                className="mt-2 w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white"
              >
                <option value={320}>320px (Low bandwidth)</option>
                <option value={480}>480px (Recommended)</option>
                <option value={640}>640px (High detail)</option>
              </select>
            </label>
          </div>
        </div>

        <div className="space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-white">
            <Shield className="h-4 w-4 text-emerald-400" />
            Privacy Controls
          </div>
          <label className="flex items-center gap-3 text-sm text-slate-300">
            <input
              type="checkbox"
              checked={persistSessions}
              onChange={(e) => setPersistSessions(e.target.checked)}
              className="h-4 w-4 rounded border-slate-700 accent-emerald-500"
            />
            Save aggregated session metrics and state transitions (raw video is never stored)
          </label>
        </div>

        <div className="flex items-center gap-3 pt-2">
          <button
            type="submit"
            className="inline-flex items-center gap-2 rounded-xl bg-emerald-500 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-emerald-400"
          >
            {saved ? <Check className="h-4 w-4" /> : null}
            {saved ? "Preferences Saved" : "Save Preferences"}
          </button>
        </div>
      </form>
    </div>
  );
}
