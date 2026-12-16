"""Control FOSSBot from a ROS camera stream using MediaPipe."""

import os
import time

import cv2
from cv_bridge import CvBridge, CvBridgeError
from fossbot_educational_description import panels, windows
from geometry_msgs.msg import Twist
from PIL import Image, ImageDraw
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, ReliabilityPolicy
from sensor_msgs.msg import Image as CameraImage

WINDOW = 'FOSSBot | Gesty'
FRAME_TIMEOUT = 0.5

# MediaPipe hand landmark indices (21 points per hand)
THUMB_TIP = 4
INDEX_MCP, INDEX_PIP, INDEX_TIP = 5, 6, 8
MIDDLE_PIP, MIDDLE_TIP = 10, 12
RING_PIP, RING_TIP = 14, 16
PINKY_PIP, PINKY_TIP = 18, 20

FORWARD_SPEED = 0.2   # metres per second
TURN_SPEED = 0.5      # radians per second


def classify_gesture(landmarks):
    """Recognize the four basic directions, OK, peace or stop.

    `landmarks` is a list of 21 points, each with `.x` and `.y` in [0, 1].
    x grows to the right, y grows downward.
    """

    index = finger_extended(landmarks, INDEX_TIP, INDEX_PIP)
    middle = finger_extended(landmarks, MIDDLE_TIP, MIDDLE_PIP)
    ring = finger_extended(landmarks, RING_TIP, RING_PIP)
    pinky = finger_extended(landmarks, PINKY_TIP, PINKY_PIP)
    fingers_folded = not (index or middle or ring or pinky)
    all_ok = (
        abs(landmarks[THUMB_TIP].x - landmarks[INDEX_TIP].x) < 0.06
        and abs(landmarks[THUMB_TIP].y - landmarks[INDEX_TIP].y) < 0.06
    )
    peace_sign = index and middle and not (ring or pinky)

    if fingers_folded:
        dx = landmarks[THUMB_TIP].x - landmarks[INDEX_MCP].x
        if abs(dx) > 0.1:
            return "left" if dx < 0 else "right"
    elif index and not (middle or ring or pinky):
        return "forward"
    elif all_ok and middle and ring and pinky:
        return "leftturn"
    elif index and middle and ring and pinky:
        return "back"
    elif peace_sign:
        return "rightturn"

    return "stop"


def finger_extended(landmarks, tip, pip):
    return landmarks[tip].y < landmarks[pip].y


class GestureMotion:
    """One second of rotation and one of forward motion per OK or V sign."""

    def __init__(self):
        self.started = None
        self.sign = None

    def command(self, gesture, now):
        if gesture == 'stop':
            self.started = self.sign = None
        elif self.started is not None and now - self.started < 2.0:
            gesture = self.sign
        if gesture in ('leftturn', 'rightturn'):
            if gesture != self.sign:
                self.sign, self.started = gesture, now
            elapsed = now - self.started
            if elapsed < 1.0:
                gesture = 'left' if gesture == 'leftturn' else 'right'
            elif elapsed < 2.0:
                gesture = 'forward'
            else:
                gesture = 'stop'  # Holding the same sign must not restart the manoeuvre.
        else:
            self.sign = self.started = None
        twist = Twist()
        if gesture == 'forward':
            twist.linear.x = FORWARD_SPEED
        elif gesture == 'back':
            twist.linear.x = -FORWARD_SPEED
        elif gesture == 'left':
            twist.angular.z = TURN_SPEED
        elif gesture == 'right':
            twist.angular.z = -TURN_SPEED
        return twist


class GestureSteering(Node):
    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mp_python
        from mediapipe.tasks.python import vision

        super().__init__('gesture_steering')
        self.mp = mp
        self.publisher = self.create_publisher(Twist, '/cmd_vel', 10)
        default_model = '/opt/hand_landmarker.task'
        if not os.path.isfile(default_model):
            default_model = os.path.expanduser('~/hand_landmarker.task')
        model_path = self.declare_parameter('model_path', default_model).value
        options = vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=model_path),
            num_hands=1)
        self.landmarker = vision.HandLandmarker.create_from_options(options)
        self.motion = GestureMotion()
        self.bridge = CvBridge()
        self.latest = None
        self.last_frame = None
        self.paused = False
        self.gesture = 'stop'
        self.preview = None
        self.create_subscription(
            CameraImage, '/webcam/image_raw', self.on_image,
            QoSProfile(depth=1, reliability=ReliabilityPolicy.BEST_EFFORT))
        windows.open_window(WINDOW, 35)
        self.create_timer(0.1, self.process_frame)

    def on_image(self, msg):
        # Drop intermediate frames instead of accumulating an inference backlog.
        self.latest = (msg, time.monotonic())

    def process_frame(self):
        if self.latest is not None:
            msg, received = self.latest
            self.latest = None
            try:
                frame = self.bridge.imgmsg_to_cv2(msg, desired_encoding='rgb8')
                self.detect(cv2.flip(frame, 1))
                self.last_frame = received
            except CvBridgeError as error:
                self.get_logger().error(str(error), throttle_duration_sec=5)
                self.last_frame = None

        now = time.monotonic()
        missing = self.last_frame is None or now - self.last_frame >= FRAME_TIMEOUT
        if missing:
            self.gesture = 'stop'
            self.preview = None
        if self.paused or missing:
            self.publisher.publish(self.motion.command('stop', now))
        else:
            self.publisher.publish(self.motion.command(self.gesture, now))

        panel = Image.new('RGB', (480, 430), panels.BG)
        if self.preview is not None:
            panel.paste(self.preview, (0, 0))
        draw = ImageDraw.Draw(panel)
        if missing:
            panels.label(draw, (240, 180), 'Brak obrazu z kamery', 20, panels.RED, True, 'mm')
        text = 'Pauza' if self.paused else 'Gest: ' + self.gesture
        panels.label(draw, (18, 395), text, 19, panels.MINT, True)
        hint = 'SPACJA  •  Wznów' if self.paused else 'SPACJA  •  STOP'
        panels.label(draw, (462, 395), hint, 15, panels.WHITE, True, 'rm')
        if windows.show(WINDOW, panel) == 32:
            self.paused = not self.paused
            self.publisher.publish(self.motion.command('stop', now))

    def detect(self, rgb):
        mp = self.mp
        result = self.landmarker.detect(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb))
        self.gesture = 'stop'
        if result.hand_landmarks:
            landmarks = result.hand_landmarks[0]
            self.gesture = classify_gesture(landmarks)
            h, w = rgb.shape[:2]
            for lm in landmarks:
                cv2.circle(rgb, (int(lm.x*w), int(lm.y*h)), 4, (86, 228, 189), -1)
        self.preview = Image.fromarray(rgb).resize((480, 360))

    def destroy_node(self):
        if rclpy.ok():
            self.publisher.publish(Twist())
        self.landmarker.close()
        return super().destroy_node()


def main():
    windows.run(GestureSteering)


if __name__ == '__main__':
    main()
