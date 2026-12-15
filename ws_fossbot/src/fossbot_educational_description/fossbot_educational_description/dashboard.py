#!/usr/bin/env python3
import cv2
import math
import numpy as np
import rclpy
from rclpy.node import Node
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan


class Dashboard(Node):
    def __init__(self):
        super().__init__("dashboard")
        self.x = 0.0
        self.y = 0.0
        self.v = 0.0
        self.historia = []

        self.create_subscription(Odometry, "/odom", self.on_odom, 10)
        self.create_subscription(LaserScan, "/scan", self.map2d, 10)
        self.create_timer(0.05, self.loop)
        self.mapa = np.zeros((400, 400, 3), dtype=np.uint8)

    def map2d(self,msg):
        for i, r in enumerate(msg.ranges):
            if msg.range_min < r < msg.range_max:
                kat = self.yaw + msg.angle_min + i * msg.angle_increment
                px = int(200 + (self.x + r * math.cos(kat)) * 20)
                py = int(200 - (self.y + r * math.sin(kat)) * 20)
                cv2.circle(self.mapa, (px, py), 1, (255, 255, 255), -1)

    def on_odom(self, msg):
        self.x = msg.pose.pose.position.x
        self.y = msg.pose.pose.position.y
        self.v = msg.twist.twist.linear.x
        q = msg.pose.pose.orientation
        self.yaw = 2 * math.atan2(q.z, q.w)

    def loop(self):
        self.historia.append(self.v)
        if len(self.historia) > 100:
            self.historia.pop(0)

        img = np.zeros((400, 400, 3), dtype=np.uint8)

        # Tekst: pozycja i predkosc
        cv2.putText(img, f"Pozycja: X={self.x:.2f} Y={self.y:.2f}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 0), 2)
        cv2.putText(img, f"Predkosc: V={self.v:.2f} m/s", (15, 65), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 0), 2)

        # Wykres predkosci na zywo
        cv2.line(img, (0, 150), (400, 150), (80, 80, 80), 1)
        for i in range(1, len(self.historia)):
            y1 = int(150 - self.historia[i - 1] * 150)
            y2 = int(150 - self.historia[i] * 150)
            cv2.line(img, ((i - 1) * 4, y1), (i * 4, y2), (0, 255, 0), 2)

        # Kropka pokazujaca pozycje 2D robota
        px = 200 + int(self.x * 20)
        py = 310 - int(self.y * 20)
        cv2.circle(img, (px, py), 6, (255, 255, 0), -1)

        cv2.imshow("Dashboard", np.hstack([img, self.mapa]))
        cv2.waitKey(1)


def main():
    rclpy.init()
    rclpy.spin(Dashboard())
    cv2.destroyAllWindows()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
