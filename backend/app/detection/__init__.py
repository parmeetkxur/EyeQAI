"""Computer vision detection package."""

from app.detection.detector import (
    DrowsinessDetector,
    StatusSmoother,
    load_model,
    EAR_THRESHOLD,
    YAW_THRESHOLD,
    CONSEC_FRAMES,
)
from app.detection.model_registry import ModelRegistry

__all__ = [
    "DrowsinessDetector",
    "StatusSmoother",
    "ModelRegistry",
    "load_model",
    "EAR_THRESHOLD",
    "YAW_THRESHOLD",
    "CONSEC_FRAMES",
]
