import os


CAMERA_INDEX = int(os.getenv("CAMERA_INDEX", "0"))
FRAME_WIDTH = int(os.getenv("FRAME_WIDTH", "640"))
FRAME_HEIGHT = int(os.getenv("FRAME_HEIGHT", "480"))
FLIP_FRAME = os.getenv("FLIP_FRAME", "1") == "1"

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "5050"))

PHOTO_DIR = os.getenv("PHOTO_DIR", "photos")

# Servo settings. Start with SERVO_MODE=mock, then switch to pca9685 on hardware.
SERVO_MODE = os.getenv("SERVO_MODE", "mock")
I2C_BUS = int(os.getenv("I2C_BUS", "1"))
PCA9685_ADDR = int(os.getenv("PCA9685_ADDR", "0x40"), 16)
PAN_CHANNEL = int(os.getenv("PAN_CHANNEL", "0"))
TILT_CHANNEL = int(os.getenv("TILT_CHANNEL", "1"))

PAN_MIN_ANGLE = float(os.getenv("PAN_MIN_ANGLE", "20"))
PAN_MAX_ANGLE = float(os.getenv("PAN_MAX_ANGLE", "160"))
TILT_MIN_ANGLE = float(os.getenv("TILT_MIN_ANGLE", "35"))
TILT_MAX_ANGLE = float(os.getenv("TILT_MAX_ANGLE", "145"))
START_PAN_ANGLE = float(os.getenv("START_PAN_ANGLE", "90"))
START_TILT_ANGLE = float(os.getenv("START_TILT_ANGLE", "90"))

PAN_SIGN = float(os.getenv("PAN_SIGN", "1"))
TILT_SIGN = float(os.getenv("TILT_SIGN", "1"))
SERVO_DEAD_ZONE_PX = int(os.getenv("SERVO_DEAD_ZONE_PX", "35"))
SERVO_KP = float(os.getenv("SERVO_KP", "0.018"))
SERVO_MAX_STEP = float(os.getenv("SERVO_MAX_STEP", "2.5"))

FACE_SCALE_FACTOR = float(os.getenv("FACE_SCALE_FACTOR", "1.15"))
FACE_MIN_NEIGHBORS = int(os.getenv("FACE_MIN_NEIGHBORS", "5"))
FACE_MIN_SIZE = int(os.getenv("FACE_MIN_SIZE", "70"))

OK_COUNTDOWN_SECONDS = float(os.getenv("OK_COUNTDOWN_SECONDS", "3"))
