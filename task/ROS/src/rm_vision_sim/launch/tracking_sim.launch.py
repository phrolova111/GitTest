# 同时启动相机、检测器和日志节点

from launch import LaunchDescription
from launch_ros.actions import Node


def generate_launch_description():
    camera_node = Node(
        package="rm_vision_sim",
        executable="camera_node",
        name="camera_node",
        output="screen",
    )

    detector_node = Node(
        package="rm_vision_sim",
        executable="detector_node",
        name="detector_node",
        output="screen",
    )

    logger_node = Node(
        package="rm_vision_sim",
        executable="logger_node",
        name="logger_node",
        output="screen",
    )

    return LaunchDescription(
        [
            camera_node,
            detector_node,
            logger_node,
        ]
    )