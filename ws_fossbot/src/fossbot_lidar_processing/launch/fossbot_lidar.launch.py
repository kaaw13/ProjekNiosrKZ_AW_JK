from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package='fossbot_lidar_processing',
            executable='fossbot_lidar_node',
            name='fossbot_lidar_node',
            output='screen'
        )
    ])

