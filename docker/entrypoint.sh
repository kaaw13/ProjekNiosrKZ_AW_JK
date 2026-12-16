#!/usr/bin/env bash
# Compose runs non-interactive commands, so ~/.bashrc is not loaded.
set -e
source /opt/ros/jazzy/setup.bash
source /fossbot_ros2/ws_fossbot/install/setup.bash
# Reset the readiness marker on container restart.
rm -f /tmp/niodsr-odom-ready
exec "$@"
