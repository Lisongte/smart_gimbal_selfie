# 智能视觉跟踪自拍云台简化版

这个小项目包含一个完整的基础流程：

- 摄像头实时采集画面
- 网页端实时显示画面
- OpenCV 人脸检测
- 根据人脸位置控制二自由度舵机
- 挥手切换滤镜
- OK 手势触发 3 秒倒计时拍照
- 默认 `mock` 舵机模式，没接硬件也能先跑视觉逻辑

## 目录

```text
main.py              主程序和网页服务
config.py            配置项和环境变量
face_tracker.py      人脸检测
gesture.py           手势识别
filters.py           图像滤镜
servo_controller.py  舵机控制，支持 mock 和 PCA9685
requirements.txt     Python 依赖
photos/              拍照后自动生成
```

## 电脑或香橙派运行

建议使用 Python 3.11。Python 3.13 会安装到新版 tasks-only 的 MediaPipe，
没有 `mp.solutions.hands`，这版代码的手势识别会不可用。

```bash
cd smart_gimbal_selfie
conda create -n gimbal311 python=3.11
conda activate gimbal311
pip install -r requirements.txt
python main.py
```

然后在电脑浏览器打开：

```text
http://香橙派IP地址:5050
```

如果是在本机测试，打开：

```text
http://127.0.0.1:5050
```

## 香橙派注意事项

如果 `opencv-python` 安装慢或失败，可以优先用系统包：

```bash
sudo apt update
sudo apt install python3-opencv
pip install flask mediapipe smbus2
```

不同香橙派系统对 `mediapipe` 支持不完全一致。如果安装不了，程序仍然可以启动，但挥手和 OK 手势不会生效；这时可以先用网页按钮测试“切换滤镜”和“拍照倒计时”。

如果网页状态栏显示：

```text
This mediapipe build has no mp.solutions
```

说明当前环境不是 Python 3.11 的传统 MediaPipe 包。请重新用上面的 conda
环境安装依赖。

## 舵机模式

默认是模拟模式：

```bash
export SERVO_MODE=mock
python3 main.py
```

接 PCA9685 后可以尝试：

```bash
export SERVO_MODE=pca9685
export I2C_BUS=1
export PCA9685_ADDR=0x40
export PAN_CHANNEL=0
export TILT_CHANNEL=1
python3 main.py
```

如果舵机方向反了，可以改：

```bash
export PAN_SIGN=-1
export TILT_SIGN=-1
```

## 调参建议

- 人脸在画面边缘但舵机不怎么动：增大 `SERVO_KP`
- 舵机抖动：增大 `SERVO_DEAD_ZONE_PX`
- 舵机转得太猛：减小 `SERVO_MAX_STEP`
- 摄像头画面左右反了：设置 `FLIP_FRAME=0`

示例：

```bash
export SERVO_KP=0.012
export SERVO_DEAD_ZONE_PX=45
export SERVO_MAX_STEP=1.5
python3 main.py
```
