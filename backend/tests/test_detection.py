"""Unit tests for the migrated DrowsinessDetector and session isolation."""

import numpy as np

from app.detection.detector import (
    CONSEC_FRAMES,
    DrowsinessDetector,
    StatusSmoother,
    _is_valid_frame,
)


def test_status_smoother_requires_consecutive_frames():
    smoother = StatusSmoother()
    assert smoother.current == "FOCUSED"

    for _ in range(CONSEC_FRAMES - 1):
        assert smoother.update("DROWSY") == "FOCUSED"

    assert smoother.update("DROWSY") == "DROWSY"


def test_is_valid_frame_guards():
    assert _is_valid_frame(None) is False
    assert _is_valid_frame(np.zeros((10, 10, 3), dtype=np.uint8)) is False
    assert _is_valid_frame(np.zeros((100, 100), dtype=np.uint8)) is False
    assert _is_valid_frame(np.zeros((64, 64, 3), dtype=np.uint8)) is True


def test_detector_processes_blank_frame_safely():
    detector = DrowsinessDetector(shared_model=None)
    try:
        frame = np.zeros((240, 320, 3), dtype=np.uint8)
        result = detector.process_frame(frame, include_annotated=False)
        assert result["face_detected"] is False
        assert result["status"] == "FOCUSED"
        assert result["annotated_frame"] is None
        assert 0 <= result["attention_score"] <= 100
    finally:
        detector.close()


def test_detectors_have_isolated_mutable_state():
    det_a = DrowsinessDetector(shared_model=None)
    det_b = DrowsinessDetector(shared_model=None)
    try:
        det_a._score_smooth = 42.0
        det_a.attention_score = 42
        det_a._event_log.append({"status": "DROWSY"})

        assert det_b.attention_score == 100
        assert det_b._score_smooth == 100.0
        assert len(det_b.get_events()) == 0
    finally:
        det_a.close()
        det_b.close()
