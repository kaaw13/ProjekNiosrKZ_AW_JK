"""Common OpenCV window and ROS shutdown handling."""

import cv2
import numpy as np
import rclpy
from rclpy.signals import SignalHandlerOptions


def open_window(name, x):
    # The Qt expanded toolbar forces a much wider minimum window size.
    cv2.namedWindow(name, cv2.WINDOW_AUTOSIZE | cv2.WINDOW_GUI_NORMAL)
    cv2.moveWindow(name, x, 90)


def show(name, panel):
    cv2.imshow(name, cv2.cvtColor(np.asarray(panel), cv2.COLOR_RGB2BGR))
    key = cv2.waitKey(1)
    if key == 27 or cv2.getWindowProperty(name, cv2.WND_PROP_VISIBLE) < 1:
        raise KeyboardInterrupt
    return key


def run(node_type):
    # Ctrl+C must leave the context valid until the controller publishes STOP.
    rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
    node = None
    try:
        node = node_type()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        if node is not None:
            node.destroy_node()
        cv2.destroyAllWindows()
        rclpy.try_shutdown()
