"""
detector.py — Drowsiness Detector (Migrated from EyeQAI app/detection.py)
==========================================================================
Preserves all original thresholds, optimizations [OPT-1]..[OPT-9], and
single-threaded MediaPipe FaceMesh guarantees per detector instance.

Enhancements for EyeQ 2.0:
- Supports injecting a shared read-only PyTorch model across sessions.
- Tracks per-state elapsed durations accurately for session summaries.
- Bounds in-memory event log and provides close() for deterministic cleanup.
"""

import logging
import math
import threading
import time
from collections import deque
from typing import Any, Optional

import cv2
import mediapipe as mp
import numpy as np

logger = logging.getLogger("eyeq.detector")

# ─── CONFIG (Preserved from EyeQAI) ────────────────────────────
EAR_THRESHOLD = 0.22
YAW_THRESHOLD = 25.0
CONSEC_FRAMES = 6
IMG_SIZE = 224
CNN_SKIP = 15
_RESET_COOLDOWN_S = 3.0
_MIN_DIM = 16

LANDMARK_SKIP = 2
POSE_SKIP = 3
MAR_SKIP = 3

PROC_WIDTH = 320
PROC_HEIGHT = 240

LEFT_EYE_IDX = [33, 160, 158, 133, 153, 144]
RIGHT_EYE_IDX = [362, 385, 387, 263, 373, 380]
MOUTH_IDX = [13, 14, 78, 308]

HEAD_3D_POINTS = np.array(
    [
        (0.0, 0.0, 0.0),
        (0.0, -330.0, -65.0),
        (-225.0, 170.0, -135.0),
        (225.0, 170.0, -135.0),
        (-150.0, -150.0, -125.0),
        (150.0, -150.0, -125.0),
    ],
    dtype=np.float64,
)

HEAD_LANDMARK_IDS = [1, 152, 33, 263, 61, 291]

_DIST_COEFFS = np.zeros((4, 1), dtype=np.float64)
_INFER_TRANSFORM: Any = None


def get_device_name() -> str:
    """Return 'cuda' or 'cpu' without importing torch unless it is already/can be loaded."""
    try:
        import torch

        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def _get_infer_transform():
    global _INFER_TRANSFORM
    if _INFER_TRANSFORM is None:
        from torchvision import transforms

        _INFER_TRANSFORM = transforms.Compose(
            [
                transforms.ToPILImage(),
                transforms.Resize((IMG_SIZE, IMG_SIZE)),
                transforms.ToTensor(),
                transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
            ]
        )
    return _INFER_TRANSFORM


def load_model(model_path: str) -> Any:
    """Load ResNet50 drowsiness classifier weights with strict=False fallback."""
    import torch
    import torch.nn as nn
    from torchvision import models

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = models.resnet50(weights=None)
    model.fc = nn.Linear(model.fc.in_features, 2)
    ckpt = torch.load(model_path, map_location=device)
    state = ckpt.get("model_state_dict", ckpt) if isinstance(ckpt, dict) else ckpt
    try:
        model.load_state_dict(state)
    except Exception:
        model.load_state_dict(state, strict=False)
    model.to(device)
    model.eval()
    return model


def _is_valid_frame(frame) -> bool:
    if frame is None:
        return False
    if not isinstance(frame, np.ndarray):
        return False
    if frame.ndim != 3 or frame.shape[2] != 3:
        return False
    if frame.shape[0] < _MIN_DIM or frame.shape[1] < _MIN_DIM:
        return False
    if frame.size == 0:
        return False
    return True


def _make_face_mesh():
    return mp.solutions.face_mesh.FaceMesh(
        static_image_mode=False,
        max_num_faces=1,
        refine_landmarks=False,
        min_detection_confidence=0.5,
        min_tracking_confidence=0.5,
    )


class StatusSmoother:
    """Stabilize status transitions over CONSEC_FRAMES consecutive predictions."""

    def __init__(self):
        self.buffer = deque(maxlen=CONSEC_FRAMES)
        self.current = "FOCUSED"

    def update(self, val: str) -> str:
        self.buffer.append(val)
        if len(self.buffer) == CONSEC_FRAMES and len(set(self.buffer)) == 1:
            self.current = val
        return self.current


class DrowsinessDetector:
    """
    Isolated per-session drowsiness & attention detector.
    MediaPipe calls are serialized via _mp_lock within this instance.
    """

    def __init__(
        self,
        model_path: Optional[str] = None,
        shared_model: Optional[Any] = None,
        max_events: int = 1000,
    ):
        if shared_model is not None:
            self.model = shared_model
            self.model_loaded = True
        elif model_path:
            try:
                self.model = load_model(model_path)
                self.model_loaded = True
                logger.info("CNN model loaded from %s", model_path)
            except Exception as exc:
                self.model = None
                self.model_loaded = False
                logger.warning("CNN model not loaded: %s", exc)
        else:
            self.model = None
            self.model_loaded = False

        self._mp_lock = threading.Lock()
        self._face_mesh = _make_face_mesh()
        self._last_reset_t = 0.0
        self._mp_err_count = 0
        self._closed = False

        self.smoother = StatusSmoother()
        self._score_smooth = 100.0
        self.attention_score = 100
        self._closed_frames = 0

        self._cnn_counter = 0
        self._cached_eye = "open"
        self._cached_conf = 0.0

        self._landmark_counter = 0
        self._pose_counter = 0
        self._mar_counter = 0
        self._cached_ear = 0.3
        self._cached_yaw = 0.0
        self._cached_mar = 0.0

        self._fps_t0 = time.monotonic()
        self._fps_frames = 0
        self._fps_current = 0.0

        self._event_log: deque = deque(maxlen=max_events)
        self._last_status = "FOCUSED"
        self._session_start_mono = time.monotonic()
        self._last_state_mono = self._session_start_mono
        self._time_in_state = {"FOCUSED": 0.0, "DROWSY": 0.0, "INATTENTIVE": 0.0}
        self._score_sum = 0
        self._score_count = 0

    def close(self) -> None:
        """Release MediaPipe FaceMesh resources cleanly."""
        if self._closed:
            return
        with self._mp_lock:
            self._closed = True
            try:
                if self._face_mesh is not None:
                    self._face_mesh.close()
            except Exception:
                pass
            self._face_mesh = None

    def _maybe_reset_face_mesh(self) -> None:
        now = time.monotonic()
        if now - self._last_reset_t < _RESET_COOLDOWN_S:
            return
        logger.warning("Resetting FaceMesh (consecutive errors: %d)", self._mp_err_count)
        try:
            if self._face_mesh is not None:
                self._face_mesh.close()
        except Exception:
            pass
        self._face_mesh = _make_face_mesh()
        self._mp_err_count = 0
        self._last_reset_t = now

    def _tick_fps(self) -> float:
        self._fps_frames += 1
        now = time.monotonic()
        elapsed = now - self._fps_t0
        if elapsed >= 1.0:
            self._fps_current = self._fps_frames / elapsed
            self._fps_frames = 0
            self._fps_t0 = now
        return self._fps_current

    @staticmethod
    def _compute_ear(lms, idx: list, w: int, h: int) -> float:
        def pt(i):
            return np.array([lms[i].x * w, lms[i].y * h])

        p = [pt(i) for i in idx]
        v1 = np.linalg.norm(p[1] - p[5])
        v2 = np.linalg.norm(p[2] - p[4])
        h1 = np.linalg.norm(p[0] - p[3])
        return float((v1 + v2) / (2.0 * h1 + 1e-6))

    def _compute_mar(self, lms, w: int, h: int) -> float:
        def dist(a, b):
            return np.linalg.norm(
                np.array([lms[a].x * w, lms[a].y * h])
                - np.array([lms[b].x * w, lms[b].y * h])
            )

        vertical = dist(MOUTH_IDX[0], MOUTH_IDX[1])
        horizontal = dist(MOUTH_IDX[2], MOUTH_IDX[3])
        return float(vertical / horizontal) if horizontal > 0 else 0.0

    @staticmethod
    def _compute_yaw(lms, w: int, h: int) -> float:
        img_pts = np.array(
            [[lms[i].x * w, lms[i].y * h] for i in HEAD_LANDMARK_IDS],
            dtype=np.float64,
        )
        f = w
        cam = np.array(
            [[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]],
            dtype=np.float64,
        )
        ok, rvec, _ = cv2.solvePnP(
            HEAD_3D_POINTS,
            img_pts,
            cam,
            _DIST_COEFFS,
            flags=cv2.SOLVEPNP_ITERATIVE,
        )
        if not ok:
            return 0.0
        rmat, _ = cv2.Rodrigues(rvec)
        sy = math.sqrt(rmat[0, 0] ** 2 + rmat[1, 0] ** 2)
        yaw = math.degrees(math.atan2(-rmat[2, 0], sy))
        return float(yaw)

    def _run_cnn(self, rgb: np.ndarray) -> None:
        self._cnn_counter += 1
        if not (self.model_loaded and self.model is not None and self._cnn_counter % CNN_SKIP == 0):
            return
        try:
            import torch

            device = next(self.model.parameters()).device
            t = _get_infer_transform()(rgb).unsqueeze(0).to(device)
            with torch.inference_mode():
                probs = torch.softmax(self.model(t), dim=1)[0].cpu().numpy()
            self._cached_conf = float(probs[1])
            self._cached_eye = "closed" if probs[1] > probs[0] else "open"
        except Exception as exc:
            logger.warning("CNN inference error: %s", exc)

    def _update_score(self, ear: float, yaw: float, status: str) -> int:
        target = 100.0
        if abs(yaw) > 20:
            target -= 30.0
        if ear < EAR_THRESHOLD:
            penalty = max(0.0, (EAR_THRESHOLD - ear) / EAR_THRESHOLD) * 50.0
            target -= penalty
        if status == "DROWSY":
            target -= 20.0
        if status == "INATTENTIVE":
            target -= 10.0
        target = max(0.0, min(100.0, target))
        self._score_smooth = 0.75 * self._score_smooth + 0.25 * target
        return int(max(0, min(100, round(self._score_smooth))))

    def process_frame(self, frame: np.ndarray, include_annotated: bool = True) -> dict:
        """Process one BGR frame and return a metrics dictionary."""
        result = {
            "status": self.smoother.current,
            "ear": 0.0,
            "yaw": 0.0,
            "eye_state": self._cached_eye,
            "eye_conf": round(self._cached_conf, 3),
            "attention_score": self.attention_score,
            "face_detected": False,
            "fps": round(self._tick_fps(), 1),
            "annotated_frame": None,
            "mar": 0.0,
            "head_direction": "CENTER",
            "timestamp": time.time(),
        }

        if self._closed or not _is_valid_frame(frame):
            if include_annotated:
                result["annotated_frame"] = np.zeros((480, 640, 3), dtype=np.uint8)
            return result

        frame = np.ascontiguousarray(frame, dtype=np.uint8)
        if include_annotated:
            result["annotated_frame"] = frame.copy()

        proc_frame = cv2.resize(frame, (PROC_WIDTH, PROC_HEIGHT), interpolation=cv2.INTER_LINEAR)
        h, w = proc_frame.shape[:2]
        proc_frame = cv2.convertScaleAbs(proc_frame, alpha=1.2, beta=25)
        rgb = np.ascontiguousarray(cv2.cvtColor(proc_frame, cv2.COLOR_BGR2RGB), dtype=np.uint8)

        with self._mp_lock:
            if self._closed or self._face_mesh is None:
                return result
            try:
                mp_result = self._face_mesh.process(rgb)
                self._mp_err_count = 0
            except Exception as exc:
                self._mp_err_count += 1
                logger.warning("MediaPipe error #%d: %s", self._mp_err_count, exc)
                if self._mp_err_count >= 3:
                    self._maybe_reset_face_mesh()
                return result

        if not mp_result or not mp_result.multi_face_landmarks:
            result["face_detected"] = False
            result["ear"] = 0.0
            result["yaw"] = 0.0
            return result

        lm = mp_result.multi_face_landmarks[0].landmark
        result["face_detected"] = True

        self._landmark_counter += 1
        if self._landmark_counter % LANDMARK_SKIP == 0:
            ear = (
                self._compute_ear(lm, LEFT_EYE_IDX, w, h)
                + self._compute_ear(lm, RIGHT_EYE_IDX, w, h)
            ) / 2.0
            self._cached_ear = ear
        else:
            ear = self._cached_ear
        result["ear"] = round(float(ear), 3)

        self._pose_counter += 1
        if self._pose_counter % POSE_SKIP == 0:
            try:
                yaw = self._compute_yaw(lm, w, h)
                self._cached_yaw = yaw
            except Exception:
                yaw = self._cached_yaw
        else:
            yaw = self._cached_yaw
        result["yaw"] = round(float(yaw), 1)

        if yaw > 15:
            result["head_direction"] = "RIGHT"
        elif yaw < -15:
            result["head_direction"] = "LEFT"
        else:
            result["head_direction"] = "CENTER"

        self._run_cnn(rgb)

        ear_open_thresh = 0.26
        ear_closed_thresh = 0.21
        if ear > ear_open_thresh:
            self._cached_eye = "OPEN"
        elif ear < ear_closed_thresh:
            self._cached_eye = "CLOSED"
        result["eye_state"] = self._cached_eye
        result["eye_conf"] = round(self._cached_conf, 3)

        self._mar_counter += 1
        if self._mar_counter % MAR_SKIP == 0:
            try:
                mar = self._compute_mar(lm, w, h)
                self._cached_mar = mar
            except Exception:
                mar = self._cached_mar
        else:
            mar = self._cached_mar
        result["mar"] = round(float(mar), 3)

        if abs(yaw) > YAW_THRESHOLD:
            raw = "INATTENTIVE"
        elif ear < EAR_THRESHOLD:
            self._closed_frames += 1
            raw = "DROWSY" if self._closed_frames > 15 else "FOCUSED"
        else:
            self._closed_frames = 0
            raw = "FOCUSED"

        status = self.smoother.update(raw)
        result["status"] = status

        self.attention_score = self._update_score(ear, yaw, status)
        result["attention_score"] = self.attention_score
        self._score_sum += self.attention_score
        self._score_count += 1

        now_mono = time.monotonic()
        elapsed_state = max(0.0, now_mono - self._last_state_mono)
        if self._last_status in self._time_in_state:
            self._time_in_state[self._last_status] += elapsed_state
        self._last_state_mono = now_mono

        if status != self._last_status:
            self._event_log.append(
                {
                    "time": time.strftime("%d %b, %I:%M:%S %p"),
                    "timestamp": time.time(),
                    "status": status,
                    "ear": round(float(ear), 3),
                    "mar": round(float(mar), 3),
                    "yaw": round(float(yaw), 1),
                    "score": int(self.attention_score),
                }
            )
        self._last_status = status

        result["fps"] = round(self._tick_fps(), 1)
        return result

    def get_events(self) -> list:
        return list(self._event_log)

    def get_summary(self) -> dict:
        summary = {
            "focused": 0,
            "drowsy": 0,
            "inattentive": 0,
            "total": len(self._event_log),
            "avg_score": round(self._score_sum / self._score_count, 1) if self._score_count else 100.0,
            "focused_seconds": round(self._time_in_state["FOCUSED"], 1),
            "drowsy_seconds": round(self._time_in_state["DROWSY"], 1),
            "inattentive_seconds": round(self._time_in_state["INATTENTIVE"], 1),
            "duration_seconds": round(time.monotonic() - self._session_start_mono, 1),
        }
        for e in self._event_log:
            key = e["status"].lower()
            if key in summary:
                summary[key] += 1
        return summary
