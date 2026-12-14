#!/usr/bin/env python3
import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist


class ClickWindow(Node):
    def __init__(self):
        super().__init__("clickwindow")
        self.img = np.zeros((600, 800, 3), dtype=np.uint8)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.msg = Twist()

        cv2.namedWindow("Click Window")
        cv2.setMouseCallback("Click Window", self.on_click)
        self.create_timer(0.05, self.loop)

    def on_click(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.msg.linear.x = 0.2 if y < 300 else -0.2

    def loop(self):
        cv2.imshow("Click Window", self.img)
        cv2.waitKey(1)
        self.pub.publish(self.msg)


def main():
    rclpy.init()
    rclpy.spin(ClickWindow())
    cv2.destroyAllWindows()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
