import cv2

import config


def clamp(value, low, high):
    return max(low, min(high, value))


class FaceTracker:
    def __init__(self):
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.classifier = cv2.CascadeClassifier(cascade_path)
        if self.classifier.empty():
            raise RuntimeError(f"Could not load Haar cascade: {cascade_path}")

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.equalizeHist(gray)
        faces = self.classifier.detectMultiScale(
            gray,
            scaleFactor=config.FACE_SCALE_FACTOR,
            minNeighbors=config.FACE_MIN_NEIGHBORS,
            minSize=(config.FACE_MIN_SIZE, config.FACE_MIN_SIZE),
        )
        if len(faces) == 0:
            return None

        x, y, w, h = max(faces, key=lambda item: item[2] * item[3])
        return {
            "x": int(x),
            "y": int(y),
            "w": int(w),
            "h": int(h),
            "cx": int(x + w / 2),
            "cy": int(y + h / 2),
        }

    @staticmethod
    def get_offset(face, frame_width, frame_height):
        if not face:
            return None

        offset_x = (face["cx"] - frame_width / 2) / (frame_width / 2)
        offset_y = (face["cy"] - frame_height / 2) / (frame_height / 2)
        return {
            "x": round(clamp(offset_x, -1.0, 1.0), 4),
            "y": round(clamp(offset_y, -1.0, 1.0), 4),
        }

    @staticmethod
    def draw(frame, face):
        if not face:
            return

        x, y, w, h = face["x"], face["y"], face["w"], face["h"]
        cx, cy = face["cx"], face["cy"]
        cv2.rectangle(frame, (x, y), (x + w, y + h), (70, 220, 90), 2)
        cv2.circle(frame, (cx, cy), 4, (70, 220, 90), -1)
        cv2.putText(
            frame,
            "Face",
            (x, max(20, y - 8)),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (70, 220, 90),
            2,
            cv2.LINE_AA,
        )
