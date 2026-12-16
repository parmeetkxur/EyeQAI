"""Shared read-only ResNet50 model registry."""

import logging
from pathlib import Path
from typing import Any, Optional

from app.detection.detector import get_device_name, load_model

logger = logging.getLogger("eyeq.model_registry")


class ModelRegistry:
    """Loads the ResNet50 model once and shares it across isolated session detectors."""

    def __init__(self, model_path: str):
        self.model_path = model_path
        self.model: Optional[Any] = None
        self.model_loaded: bool = False
        self.device: str = "cpu"
        self.load_error: Optional[str] = None

    def load(self) -> None:
        if not self.model_path:
            self.model = None
            self.model_loaded = False
            self.load_error = "MODEL_PATH not configured"
            logger.info("%s — running in EAR + Head-Pose fallback mode", self.load_error)
            return

        path = Path(self.model_path)
        if not path.is_file():
            self.model = None
            self.model_loaded = False
            self.load_error = f"Model file not found at {path}"
            logger.warning("%s — running in EAR + Head-Pose fallback mode", self.load_error)
            return

        try:
            self.model = load_model(str(path))
            self.device = get_device_name()
            self.model_loaded = True
            self.load_error = None
            logger.info("ResNet50 model loaded from %s on device=%s", path, self.device)
        except Exception as exc:
            self.model = None
            self.model_loaded = False
            self.load_error = str(exc)
            logger.warning("Failed to load ResNet50 model (%s) — running in fallback mode", exc)

    def unload(self) -> None:
        self.model = None
        self.model_loaded = False
