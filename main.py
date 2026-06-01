import os

LOCAL_MPLCONFIGDIR = os.path.join(os.path.dirname(__file__), ".matplotlib")
os.environ.setdefault("MPLCONFIGDIR", LOCAL_MPLCONFIGDIR)
os.makedirs(LOCAL_MPLCONFIGDIR, exist_ok=True)

import threading
import time
from datetime import datetime

import cv2
import numpy as np
from flask import Flask, Response, jsonify, render_template_string

import config
from face_tracker import FaceTracker
from filters import FilterManager, apply_filter
from gesture import GestureDetector


app = Flask(__name__)

latest_frame = None
latest_status = {}
frame_lock = threading.Lock()


HTML = """
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>智能视觉跟踪自拍云台</title>
  <style>
    body {
      margin: 0;
      font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: #101418;
      color: #eef3f8;
    }
    main {
      max-width: 980px;
      margin: 0 auto;
      padding: 20px;
    }
    h1 {
      font-size: 24px;
      margin: 0 0 14px;
      font-weight: 700;
    }
    .panel {
      display: grid;
      grid-template-columns: minmax(0, 1fr) 220px;
      gap: 16px;
      align-items: start;
    }
    .video {
      width: 100%;
      background: #000;
      border: 1px solid #2a333c;
    }
    .status {
      border: 1px solid #2a333c;
      padding: 12px;
      background: #151b21;
    }
    .row {
      display: flex;
      justify-content: space-between;
      gap: 10px;
      padding: 7px 0;
      border-bottom: 1px solid #26313a;
      font-size: 14px;
    }
    .row:last-child {
      border-bottom: 0;
    }
    button {
      width: 100%;
      margin-top: 10px;
      padding: 9px 10px;
      border: 0;
      background: #3d8bfd;
      color: white;
      font-weight: 650;
      cursor: pointer;
    }
    button.secondary {
      background: #2f3943;
    }
    @media (max-width: 760px) {
      .panel {
        grid-template-columns: 1fr;
      }
    }
  </style>
</head>
<body>
  <main>
    <h1>智能视觉跟踪自拍云台</h1>
    <div class="panel">
      <img class="video" src="/video_feed" alt="实时画面">
      <aside class="status">
        <div class="row"><span>状态</span><strong id="tracking">-</strong></div>
        <div class="row"><span>滤镜</span><strong id="filter">-</strong></div>
        <div class="row"><span>手势</span><strong id="gesture">-</strong></div>
        <div class="row"><span>倒计时</span><strong id="countdown">-</strong></div>
        <div class="row"><span>偏移</span><strong id="offset">-</strong></div>
        <div class="row"><span>照片</span><strong id="photo">-</strong></div>
        <button onclick="fetch('/api/filter/next', {method: 'POST'})">切换滤镜</button>
        <button class="secondary" onclick="fetch('/api/photo', {method: 'POST'})">手动拍照倒计时</button>
      </aside>
    </div>
  </main>
  <script>
    async function refreshStatus() {
      const res = await fetch('/status');
      const data = await res.json();
      document.getElementById('tracking').textContent = data.tracking || '-';
      document.getElementById('filter').textContent = data.filter || '-';
      document.getElementById('gesture').textContent = data.gesture || '-';
      document.getElementById('countdown').textContent = data.countdown || '-';
      document.getElementById('offset').textContent = data.offset_text || '-';
      document.getElementById('photo').textContent = data.last_photo || '-';
    }
    setInterval(refreshStatus, 400);
    refreshStatus();
  </script>
</body>
</html>
"""


def draw_overlay(frame, status):
    h, w = frame.shape[:2]
    cv2.line(frame, (w // 2 - 18, h // 2), (w // 2 + 18, h // 2), (255, 255, 255), 1)
    cv2.line(frame, (w // 2, h // 2 - 18), (w // 2, h // 2 + 18), (255, 255, 255), 1)

    lines = [
        f"Filter: {status.get('filter', '-')}",
        f"Tracking: {status.get('tracking', '-')}",
        f"Gesture: {status.get('gesture', '-')}",
    ]
    for idx, text in enumerate(lines):
        y = 28 + idx * 28
        cv2.putText(frame, text, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (0, 0, 0), 4, cv2.LINE_AA)
        cv2.putText(frame, text, (16, y), cv2.FONT_HERSHEY_SIMPLEX, 0.62, (245, 245, 245), 1, cv2.LINE_AA)

    countdown = status.get("countdown")
    if countdown:
        cv2.putText(frame, countdown, (w // 2 - 38, h // 2 - 42), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (0, 0, 0), 8, cv2.LINE_AA)
        cv2.putText(frame, countdown, (w // 2 - 38, h // 2 - 42), cv2.FONT_HERSHEY_SIMPLEX, 2.4, (255, 255, 255), 3, cv2.LINE_AA)


def make_no_camera_frame():
    frame = np.zeros((config.FRAME_HEIGHT, config.FRAME_WIDTH, 3), dtype=np.uint8)
    frame[:] = (20, 24, 28)
    cv2.putText(
        frame,
        "No camera frame",
        (40, config.FRAME_HEIGHT // 2),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.0,
        (230, 230, 230),
        2,
        cv2.LINE_AA,
    )
    return frame


def open_camera():
    cap = cv2.VideoCapture(config.CAMERA_INDEX)
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)

    if not cap.isOpened():
        print(
            "Camera is not available yet. On macOS, allow Camera access for Terminal "
            "in System Settings, then restart this program."
        )
    return cap


class AppRuntime:
    def __init__(self):
        os.makedirs(config.PHOTO_DIR, exist_ok=True)
        self.face_tracker = FaceTracker()
        self.gesture_detector = GestureDetector()
        self.filter_manager = FilterManager()
        self.countdown_started_at = None
        self.last_photo = ""
        self.manual_next_filter = False
        self.manual_photo = False

    def request_next_filter(self):
        self.manual_next_filter = True

    def request_photo(self):
        self.manual_photo = True

    def camera_loop(self, cap):
        global latest_frame, latest_status

        while True:
            ok, frame = cap.read() if cap and cap.isOpened() else (False, None)
            if not ok:
                frame = make_no_camera_frame()
                time.sleep(0.05)

            if config.FLIP_FRAME:
                frame = cv2.flip(frame, 1)

            h, w = frame.shape[:2]
            raw_for_detection = frame.copy()

            face = self.face_tracker.detect(raw_for_detection)
            tracking = "No face"
            offset = None
            if face:
                offset = self.face_tracker.get_offset(face, w, h)
                tracking = "Face locked"

            gesture_result = self.gesture_detector.process(frame)
            gesture_text = gesture_result.message

            if gesture_result.wave_event or self.manual_next_filter:
                self.filter_manager.next()
                gesture_text = "Wave: filter changed"
                self.manual_next_filter = False

            if gesture_result.ok_event or self.manual_photo:
                self.countdown_started_at = time.time()
                gesture_text = "OK: countdown"
                self.manual_photo = False

            display_frame = apply_filter(frame, self.filter_manager.index)
            if face:
                self.face_tracker.draw(display_frame, face)

            countdown_text = self._update_countdown(display_frame)

            status = {
                "tracking": tracking,
                "filter": self.filter_manager.name,
                "gesture": gesture_text,
                "countdown": countdown_text,
                "offset": offset,
                "offset_text": self._format_offset(offset),
                "last_photo": self.last_photo,
            }
            draw_overlay(display_frame, status)

            with frame_lock:
                latest_frame = display_frame.copy()
                latest_status = status

            time.sleep(0.01)

    def _format_offset(self, offset):
        if offset is None:
            return ""
        return f"x {offset['x']:.2f}, y {offset['y']:.2f}"

    def _update_countdown(self, frame):
        if self.countdown_started_at is None:
            return ""

        elapsed = time.time() - self.countdown_started_at
        remaining = config.OK_COUNTDOWN_SECONDS - elapsed
        if remaining > 0:
            return str(int(remaining) + 1)

        filename = datetime.now().strftime("photo_%Y%m%d_%H%M%S.jpg")
        path = os.path.join(config.PHOTO_DIR, filename)
        cv2.imwrite(path, frame)
        self.last_photo = filename
        self.countdown_started_at = None
        return "Saved"


runtime = AppRuntime()


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/video_feed")
def video_feed():
    return Response(generate_stream(), mimetype="multipart/x-mixed-replace; boundary=frame")


@app.route("/status")
def status():
    with frame_lock:
        return jsonify(latest_status)


@app.route("/api/filter/next", methods=["POST"])
def api_next_filter():
    runtime.request_next_filter()
    return jsonify({"ok": True})


@app.route("/api/photo", methods=["POST"])
def api_photo():
    runtime.request_photo()
    return jsonify({"ok": True})


def generate_stream():
    while True:
        with frame_lock:
            frame = None if latest_frame is None else latest_frame.copy()

        if frame is None:
            frame = make_no_camera_frame()

        ok, encoded = cv2.imencode(".jpg", frame, [int(cv2.IMWRITE_JPEG_QUALITY), 82])
        if ok:
            yield b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + encoded.tobytes() + b"\r\n"

        time.sleep(0.03)


if __name__ == "__main__":
    camera = open_camera()
    thread = threading.Thread(target=runtime.camera_loop, args=(camera,), daemon=True)
    thread.start()
    app.run(host=config.HOST, port=config.PORT, threaded=True)
