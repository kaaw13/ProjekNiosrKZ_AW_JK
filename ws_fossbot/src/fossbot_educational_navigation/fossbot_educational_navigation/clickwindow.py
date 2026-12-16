#!/usr/bin/env python3
"""Click or press Space to control the robot."""

import cv2
from fossbot_educational_description import panels, windows
from geometry_msgs.msg import Twist
import rclpy
from rclpy.node import Node

WINDOW = 'FOSSBot | Sterowanie'


class ClickWindow(Node):
    def __init__(self):
        super().__init__('clickwindow')
        self.pub = self.create_publisher(Twist, '/cmd_vel', 10)
        self.msg = Twist()
        windows.open_window(WINDOW, 35)
        cv2.setMouseCallback(WINDOW, self.on_click)
        self.create_timer(0.05, self.loop)

    def on_click(self, event, x, y, flags, param):
        if event == cv2.EVENT_LBUTTONDOWN:
            self.msg.linear.x = panels.velocity_at(y)
        elif event == cv2.EVENT_RBUTTONDOWN:
            self.msg.linear.x = 0.0

    def loop(self):
        if windows.show(WINDOW, panels.controls(self.msg.linear.x)) == 32:
            self.msg.linear.x = 0.0
        self.pub.publish(self.msg)

    def destroy_node(self):
        if rclpy.ok():
            self.pub.publish(Twist())
        return super().destroy_node()


def main():
    windows.run(ClickWindow)


if __name__ == '__main__':
    main()
