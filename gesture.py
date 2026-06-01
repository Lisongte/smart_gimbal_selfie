from collections import deque
from dataclasses import dataclass
import math
import time
from typing import Optional, Tuple

import cv2


@dataclass
class GestureResult:
    ok_event: bool = False
    ok_active: bool = False
    wave_event: bool = False
    hand_center: Optional[Tuple[int, int]] = None
    message: str = "MediaPipe not loaded"


class GestureDetector:
    def __init__(self):
        self.enabled = False
        self.import_error = ""
        self.mp_hands = None
        self.mp_draw = None
        self.hands = None
        self.x_history = deque(maxlen=24)
        self.ok_started_at = None
        self.last_ok_event_at = 0
        self.last_wave_event_at = 0

        try:
            import mediapipe as mp

            if not hasattr(mp, "solutions"):
                raise RuntimeError(
                    "This mediapipe build has no mp.solutions. Use Python 3.11 "
                    "and install mediapipe==0.10.21."
                )

            self.mp_hands = mp.solutions.hands
            self.mp_draw = mp.solutions.drawing_utils
            self.hands = self.mp_hands.Hands(
                static_image_mode=False,
                max_num_hands=1,
                model_complexity=0,
                min_detection_confidence=0.55,
                min_tracking_confidence=0.5,
            )
            self.enabled = True
        except Exception as exc:
            self.enabled = False
            self.import_error = f"{type(exc).__name__}: {exc}"

    def process(self, frame):
        if not self.enabled:
            detail = self.import_error or "Install mediapipe to enable gestures"
            return GestureResult(message=detail)

        now = time.time()
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        result = self.hands.process(rgb)
        if not result.multi_hand_landmarks:
            self.ok_started_at = None
            return GestureResult(message="No hand")

        hand_landmarks = result.multi_hand_landmarks[0]
        landmarks = hand_landmarks.landmark
        h, w = frame.shape[:2]

        center_x = sum(landmarks[i].x for i in [0, 5, 9, 13, 17]) / 5.0
        center_y = sum(landmarks[i].y for i in [0, 5, 9, 13, 17]) / 5.0
        center_px = (int(center_x * w), int(center_y * h))

        wave_event = self._detect_wave(now, center_x)
        ok_active, ok_event, ok_message = self._detect_ok(now, landmarks)

        self.mp_draw.draw_landmarks(
            frame,
            hand_landmarks,
            self.mp_hands.HAND_CONNECTIONS,
        )
        cv2.circle(frame, center_px, 5, (255, 180, 40), -1)

        message = ok_message if ok_active else "Hand detected"
        if wave_event:
            message = "Wave detected"

        return GestureResult(
            ok_event=ok_event,
            ok_active=ok_active,
            wave_event=wave_event,
            hand_center=center_px,
            message=message,
        )

    def _detect_wave(self, now, center_x):
        self.x_history.append((now, center_x))
        while self.x_history and now - self.x_history[0][0] > 1.2:
            self.x_history.popleft()

        if now - self.last_wave_event_at < 1.5 or len(self.x_history) < 6:
            return False

        xs = [x for _, x in self.x_history]
        if max(xs) - min(xs) < 0.18:
            return False

        directions = []
        for left, right in zip(xs, xs[1:]):
            diff = right - left
            if abs(diff) > 0.025:
                directions.append(1 if diff > 0 else -1)

        turns = sum(1 for a, b in zip(directions, directions[1:]) if a != b)
        if turns >= 1:
            self.last_wave_event_at = now
            self.x_history.clear()
            return True
        return False

    def _distance(self, landmarks, left_index, right_index):
        left = landmarks[left_index]
        right = landmarks[right_index]
        return math.hypot(left.x - right.x, left.y - right.y)

    def _finger_extended(self, landmarks, tip_index, pip_index):
        return landmarks[tip_index].y < landmarks[pip_index].y

    def _detect_ok(self, now, landmarks):
        hand_size = max(self._distance(landmarks, 0, 9), 0.001)
        pinch_ratio = self._distance(landmarks, 4, 8) / hand_size
        middle_open = self._finger_extended(landmarks, 12, 10)
        ring_open = self._finger_extended(landmarks, 16, 14)
        pinky_open = self._finger_extended(landmarks, 20, 18)
        open_fingers = sum([middle_open, ring_open, pinky_open])
        ok_active = pinch_ratio < 0.42 and open_fingers >= 2

        if ok_active:
            if self.ok_started_at is None:
                self.ok_started_at = now
        else:
            self.ok_started_at = None

        hold_time = 0 if self.ok_started_at is None else now - self.ok_started_at
        ok_event = False
        if (
            ok_active
            and self.ok_started_at is not None
            and hold_time > 0.3
            and now - self.last_ok_event_at > 5.0
        ):
            ok_event = True
            self.last_ok_event_at = now
            self.ok_started_at = None

        message = f"OK hold {hold_time:.1f}s" if ok_active else "Hand detected"
        return ok_active, ok_event, message
