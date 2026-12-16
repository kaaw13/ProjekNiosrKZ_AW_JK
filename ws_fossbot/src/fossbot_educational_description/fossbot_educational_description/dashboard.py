#!/usr/bin/env python3
"""Display odometry and a rolling LiDAR map."""

from collections import deque
import math
import time

import cv2
from nav_msgs.msg import Odometry
import numpy as np
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String

from . import panels, windows
from .panels import MAP_SIZE, SCALE

WINDOW = 'FOSSBot | Dashboard'


class Dashboard(Node):
    def __init__(self):
        super().__init__('dashboard')
        self.x = self.y = self.v = 0.0
        self.yaw = None
        self.last_odom = None
        self.lidar_status = None
        self.last_lidar_status = None
        self.historia = deque(maxlen=100)
        self.mapa = np.zeros((MAP_SIZE, MAP_SIZE, 3), dtype=np.uint8)
        self.center_x = self.center_y = 0
        self.window_open = False
        self.create_subscription(Odometry, '/odom', self.on_odom, 10)
        self.create_subscription(LaserScan, '/scan', self.map2d, qos_profile_sensor_data)
        self.create_subscription(String, '/lidar_status', self.on_lidar_status, 1)
        self.create_timer(0.05, self.loop)

    def on_lidar_status(self, msg):
        self.lidar_status = msg.data
        self.last_lidar_status = time.monotonic()

    def pixel(self, x, y):
        return (round(MAP_SIZE/2 + (x - self.center_x) * SCALE),
                round(MAP_SIZE/2 - (y - self.center_y) * SCALE))

    def map2d(self, msg):
        if self.yaw is None:
            return
        for i, r in enumerate(msg.ranges):
            if msg.range_min < r < msg.range_max:
                angle = self.yaw + msg.angle_min + i * msg.angle_increment
                point = self.pixel(self.x + r * math.cos(angle), self.y + r * math.sin(angle))
                cv2.circle(self.mapa, point, 1, (255, 255, 255), -1)

    def on_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y
        self.v = msg.twist.twist.linear.x
        q = msg.pose.pose.orientation
        self.yaw = 2 * math.atan2(q.z, q.w)
        self.last_odom = time.monotonic()
        # Shift by whole metres to preserve the grid and the visible scan history.
        if max(abs(self.x - self.center_x), abs(self.y - self.center_y)) > 6:
            dx = round(self.x) - self.center_x
            dy = round(self.y) - self.center_y
            self.center_x += dx
            self.center_y += dy
            shift = np.float32([[1, 0, -dx*SCALE], [0, 1, dy*SCALE]])
            self.mapa = cv2.warpAffine(self.mapa, shift, (MAP_SIZE, MAP_SIZE))

    def loop(self):
        if not self.window_open:
            windows.open_window(WINDOW, 540)
            self.window_open = True
        now = time.monotonic()
        live = self.last_odom is not None and now - self.last_odom < 1.0
        lidar_live = self.last_lidar_status is not None and now - self.last_lidar_status < 1.0
        self.historia.append(self.v if live else None)
        panel = panels.dashboard(self.x, self.y, self.v, self.historia, self.mapa,
                                 self.pixel(self.x, self.y), self.yaw, live,
                                 lidar_status=self.lidar_status if lidar_live else None)
        windows.show(WINDOW, panel)


def main():
    windows.run(Dashboard)


if __name__ == '__main__':
    main()
