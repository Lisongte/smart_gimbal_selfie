import cv2


FILTER_NAMES = [
    "Original",
    "Grayscale",
    "High Contrast",
    "Edge",
    "Sketch",
]


def apply_filter(frame, filter_index):
    name = FILTER_NAMES[filter_index % len(FILTER_NAMES)]

    if name == "Original":
        return frame

    if name == "Grayscale":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)

    if name == "High Contrast":
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        enhanced_l = clahe.apply(l_channel)
        enhanced = cv2.merge((enhanced_l, a_channel, b_channel))
        return cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)

    if name == "Edge":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 80, 160)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)

    if name == "Sketch":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        inverted = 255 - gray
        blurred = cv2.GaussianBlur(inverted, (21, 21), 0)
        sketch = cv2.divide(gray, 255 - blurred, scale=256)
        return cv2.cvtColor(sketch, cv2.COLOR_GRAY2BGR)

    return frame


class FilterManager:
    def __init__(self):
        self.index = 0

    @property
    def name(self):
        return FILTER_NAMES[self.index % len(FILTER_NAMES)]

    def next(self):
        self.index = (self.index + 1) % len(FILTER_NAMES)
        return self.name
