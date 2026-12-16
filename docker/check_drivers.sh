#!/usr/bin/env bash
set -e
source /opt/ros/jazzy/setup.bash
source /fossbot_ros2/ws_fossbot/install/setup.bash

# Require a real sample before starting the interface. Gazebo stops publishing
# odometry while paused, so subsequent checks only verify the ROS nodes.
ready=/tmp/niodsr-odom-ready
if [[ ! -f "$ready" ]]; then
    ros2 topic echo /odom --once --field pose.pose.position
    touch "$ready"
else
    nodes=$(ros2 node list)
    grep -Fxq /fossbot_sim_hw <<< "$nodes"
    grep -Fxq /ros_gz_bridge <<< "$nodes"
fi
