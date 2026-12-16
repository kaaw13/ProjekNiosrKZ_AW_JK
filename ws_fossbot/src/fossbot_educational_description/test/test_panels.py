"""Test the UI without opening windows."""

import unittest

from fossbot_educational_description import panels
import numpy as np


class TestPanels(unittest.TestCase):
    def test_click_targets(self):
        for y, speed in [(0, 0.2), (189, 0.2), (190, 0.0), (269, 0.0),
                         (270, -0.2), (459, -0.2)]:
            self.assertEqual(panels.velocity_at(y), speed)
            self.assertEqual(panels.controls(speed).size, panels.CONTROL_SIZE)

    def test_dashboard_waiting_and_live(self):
        scan = np.zeros((400, 400, 3), dtype=np.uint8)
        for live in (False, True):
            panel = panels.dashboard(0, 0, 0, [None, 0.2, -0.2], scan,
                                     (200, 200), 0.0 if live else None, live)
            self.assertEqual(panel.size, (820, 520))
