"""Run LiDAR processing, the dashboard and one velocity publisher."""

import os

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, Shutdown
from launch.conditions import IfCondition, UnlessCondition
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    gestures = LaunchConfiguration('gestures')
    # GUI event handling must keep working while Gazebo is paused.
    options = dict(output='screen', parameters=[{'use_sim_time': False}],
                   on_exit=Shutdown())
    return LaunchDescription([
        DeclareLaunchArgument('gestures', default_value='false', choices=['true', 'false']),
        Node(package='fossbot_lidar_processing', executable='fossbot_lidar_node',
             parameters=[{'use_sim_time': False}], output='screen',
             ros_arguments=['--log-level', 'warn']),
        Node(package='fossbot_gesture_control', executable='gesture_steering',
             condition=IfCondition(gestures),
             additional_env={'PYTHONPATH': '/opt/gesture-python:' + os.getenv('PYTHONPATH', '')},
             **options),
        Node(package='fossbot_educational_navigation', executable='clickwindow',
             condition=UnlessCondition(gestures), **options),
        Node(package='fossbot_educational_description', executable='dashboard', **options),
    ])
