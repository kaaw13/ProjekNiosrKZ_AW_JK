"""Exercise gesture commands without a webcam or a MediaPipe installation."""

from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from fossbot_gesture_control.gesture_steering import (
    classify_gesture, GestureMotion, GestureSteering,
)


class TestSteering(unittest.TestCase):
    def test_turns_and_forward_phase(self):
        for extended, sign, speed in [((12, 16, 20), 'leftturn', 0.5),
                                      ((8, 12), 'rightturn', -0.5)]:
            hand = [SimpleNamespace(x=0.5, y=0.5) for _ in range(21)]
            for index in extended:
                hand[index].y = 0.2
            self.assertEqual(classify_gesture(hand), sign)
            motion = GestureMotion()
            self.assertEqual(motion.command(sign, 10).angular.z, speed)
            self.assertEqual(motion.command(sign, 11).linear.x, 0.2)
            stop = motion.command(sign, 12.1)
            self.assertEqual((stop.angular.z, stop.linear.x), (0.0, 0.0))

    def test_stop_interrupts_turn(self):
        motion = GestureMotion()
        motion.command('leftturn', 10)
        stop = motion.command('stop', 10.1)
        self.assertEqual((stop.angular.z, stop.linear.x), (0.0, 0.0))
        self.assertEqual(motion.command('rightturn', 10.2).angular.z, -0.5)

    @patch('fossbot_gesture_control.gesture_steering.windows.show', return_value=-1)
    def test_camera_timeout(self, show):
        node = SimpleNamespace(latest=None, last_frame=-1.0, motion=GestureMotion(),
                               publisher=Mock(), gesture='forward', paused=False)
        GestureSteering.process_frame(node)
        cmd = node.publisher.publish.call_args.args[0]
        self.assertEqual((cmd.angular.z, cmd.linear.x), (0.0, 0.0))
        self.assertEqual(node.gesture, 'stop')
