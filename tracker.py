"""
tracker.py
Camera capture and MediaPipe hand-landmark tracking.

Degrades gracefully: if mediapipe is not installed or no webcam is found,
all methods return None/empty and the app runs in keyboard-only mode.

Classes:
    HandTracker  - context-managed wrapper; call .update() once per frame.
    Smoother     - exponential-lag low-pass filter.
"""

import math
import os

import cv2
import pygame

from constants import WIDTH, HEIGHT, FPS, CAM_R_MIN, CAM_R_MAX

try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python.vision import (
        HandLandmarker,
        HandLandmarkerOptions,
        RunningMode,
    )

    MP_AVAILABLE = True
except ImportError:
    MP_AVAILABLE = False
    print("mediapipe not found -- keyboard-only mode")

MODEL_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "hand_landmarker.task",
)

# Pairs of landmark indices that form the hand skeleton overlay
_HAND_CONNECTIONS: list[tuple[int, int]] = [
    (0, 1),
    (1, 2),
    (2, 3),
    (3, 4),
    (0, 5),
    (5, 6),
    (6, 7),
    (7, 8),
    (0, 9),
    (9, 10),
    (10, 11),
    (11, 12),
    (0, 13),
    (13, 14),
    (14, 15),
    (15, 16),
    (0, 17),
    (17, 18),
    (18, 19),
    (19, 20),
    (5, 9),
    (9, 13),
    (13, 17),
]


class Smoother:
    """Single-pole IIR (exponential) low-pass filter."""

    def __init__(self, lag: float, initial: float = 0.0) -> None:
        self.lag = lag  # 0 = no lag, 0.99 = very slow
        self.value = initial

    def update(self, target: float) -> float:
        self.value += (target - self.value) * (1.0 - self.lag)
        return self.value


class HandTracker:
    """
    Wraps OpenCV capture and MediaPipe HandLandmarker.

    Landmark indices used:
        WRIST=0  THUMB_TIP=4  INDEX_TIP=8  MIDDLE_TIP=12  RING_TIP=16  PINKY_TIP=20
    """

    WRIST = 0
    THUMB = 4
    INDEX = 8
    MIDDLE = 12
    RING = 16
    PINKY = 20

    def __init__(self) -> None:
        self.left_lm = None   # list of (x, y, z) normalised to [0, 1]
        self.right_lm = None
        self.cap = None
        self.landmarker = None
        self._timestamp_ms = 0
        self.display_bgr = None  # annotated BGR frame for background display

        if not MP_AVAILABLE:
            return

        self.cap = cv2.VideoCapture(0)
        if not self.cap.isOpened():
            self.cap = None
            return

        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

        opts = HandLandmarkerOptions(  # type: ignore[attr-defined]
            base_options=mp_python.BaseOptions(model_asset_path=MODEL_PATH),  # type: ignore[attr-defined]
            running_mode=RunningMode.VIDEO,  # type: ignore[attr-defined]
            num_hands=2,
            min_hand_detection_confidence=0.55,
            min_hand_presence_confidence=0.55,
            min_tracking_confidence=0.50,
        )
        self.landmarker = HandLandmarker.create_from_options(opts)  # type: ignore[attr-defined]

    def update(self) -> None:
        """Read one camera frame and run hand detection."""
        if self.cap is None or self.landmarker is None:
            return

        ret, frame = self.cap.read()
        if not ret:
            return

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        self._timestamp_ms += int(1000 / FPS)
        result = self.landmarker.detect_for_video(
            mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb),  # type: ignore[attr-defined]
            self._timestamp_ms,
        )

        self.left_lm = self.right_lm = None
        disp = frame.copy()
        h, w = rgb.shape[:2]

        if result.hand_landmarks:
            hands = [[(lm.x, lm.y, lm.z) for lm in hl] for hl in result.hand_landmarks]
            # Sort left-to-right by wrist x position
            hands.sort(key=lambda pts: pts[0][0])

            if len(hands) == 1:
                if hands[0][0][0] < 0.5:
                    self.left_lm = hands[0]
                else:
                    self.right_lm = hands[0]
            elif len(hands) >= 2:
                self.left_lm = hands[0]
                self.right_lm = hands[-1]

            hand_configs = [
                (self.left_lm, (80, 130, 255), "L-CAM"),
                (self.right_lm, (50, 220, 80), "R-GROW"),
            ]
            for lm_pts, colour, tag in hand_configs:
                if lm_pts is None:
                    continue
                px = [(int(x * w), int(y * h)) for x, y, _ in lm_pts]
                for a, b in _HAND_CONNECTIONS:
                    cv2.line(disp, px[a], px[b], colour, 2)
                for p in px:
                    cv2.circle(disp, p, 4, colour, -1)
                cv2.putText(
                    disp,
                    tag,
                    (px[0][0] - 20, px[0][1] - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    colour,
                    1,
                )

        self.display_bgr = disp

    def get_full_frame(self) -> pygame.Surface | None:
        """Return the annotated camera frame as a pygame Surface, or None."""
        if self.display_bgr is None:
            return None
        rgb = cv2.cvtColor(self.display_bgr, cv2.COLOR_BGR2RGB)
        rgb = cv2.resize(rgb, (WIDTH, HEIGHT))
        return pygame.surfarray.make_surface(rgb.swapaxes(0, 1))

    def right_growth(self) -> float | None:
        """
        Openness of the right hand as a [0, 1] growth signal.
        Returns None when the right hand is not visible.
        """
        if not self.right_lm:
            return None
        avg = (
            sum(
                math.dist(self.right_lm[self.WRIST], self.right_lm[i])
                for i in (self.THUMB, self.INDEX, self.MIDDLE, self.RING, self.PINKY)
            )
            / 5
        )
        return min(1.0, max(0.0, (avg - 0.08) / 0.22))

    def left_orbit(self) -> tuple[float | None, float | None]:
        """
        Wrist position of the left hand as (azimuth_delta, elevation_delta).
        Returns (None, None) when the left hand is not visible.
        """
        if not self.left_lm:
            return None, None
        az = (self.left_lm[self.WRIST][0] - 0.5) * 360.0
        el = (0.5 - self.left_lm[self.WRIST][1]) * 120.0
        return az, el

    def left_pinch(self) -> float | None:
        """
        Thumb-index distance of the left hand mapped to camera radius in [CAM_R_MIN, CAM_R_MAX].
        Returns None when the left hand is not visible.
        """
        if not self.left_lm:
            return None
        d = math.dist(self.left_lm[self.THUMB], self.left_lm[self.INDEX])
        t = min(1.0, max(0.0, (d - 0.02) / 0.33))
        return CAM_R_MIN + t * (CAM_R_MAX - CAM_R_MIN)

    def close(self) -> None:
        """Release camera and model resources."""
        if self.cap:
            self.cap.release()
        if self.landmarker:
            self.landmarker.close()