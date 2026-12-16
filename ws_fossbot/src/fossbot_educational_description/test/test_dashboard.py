"""Check map updates for both ROS topic arrival orders."""

import unittest

from fossbot_educational_description.dashboard import Dashboard
from nav_msgs.msg import Odometry
import rclpy
from sensor_msgs.msg import LaserScan


class TestDashboard(unittest.TestCase):
    """Run callbacks directly without starting the GUI or Gazebo."""

    def setUp(self):
        rclpy.init(args=[])
        self.addCleanup(rclpy.shutdown)
        self.dashboard = Dashboard()
        self.addCleanup(self.dashboard.destroy_node)
        self.scan = LaserScan(range_min=0.1, range_max=5.0, ranges=[1.0])

    def test_scan_before_odometry(self):
        """Ignore early scans and start drawing after the first pose."""
        self.dashboard.map2d(self.scan)
        self.assertFalse(self.dashboard.mapa.any())

        odom = Odometry()
        odom.pose.pose.orientation.w = 1.0
        self.dashboard.on_odom(odom)
        self.dashboard.map2d(self.scan)
        self.assertTrue(self.dashboard.mapa[200, 220].all())

    def test_odometry_before_scan(self):
        """Use the initial heading when odometry arrives first."""
        odom = Odometry()
        odom.pose.pose.orientation.w = 0.0
        odom.pose.pose.orientation.z = 1.0
        self.dashboard.on_odom(odom)
        self.dashboard.map2d(self.scan)
        self.assertTrue(self.dashboard.mapa[200, 180].all())

    def test_robot_stays_on_map_after_long_drive(self):
        """Recenter the map after driving beyond the original 20 m view."""
        odom = Odometry()
        odom.pose.pose.position.x = 32.0
        odom.pose.pose.orientation.w = 1.0
        self.dashboard.on_odom(odom)
        self.dashboard.map2d(self.scan)
        self.assertEqual(self.dashboard.pixel(32.0, 0.0), (200, 200))
        self.assertTrue(self.dashboard.mapa[200, 220].all())
