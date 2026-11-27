# 生成 640x480 蓝圆模拟图像，并以 10 Hz 发布

import random
import time

import cv2
import numpy as np
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image


class CameraNode(Node):
    WIDTH = 640
    HEIGHT = 480
    RADIUS = 20

    def __init__(self):
        super().__init__("camera_node")

        self.publisher = self.create_publisher(Image, "/image_raw", 10)

        self.x = float(self.WIDTH // 2)
        self.y = float(self.HEIGHT // 2)

        self.random = random.Random(42)
        self.dx = float(self.random.choice([-3, -2, 2, 3]))
        self.dy = float(self.random.choice([-2, -1, 1, 2]))

        # 预先创建图像和消息，减少每帧的内存分配。
        self.frame = np.zeros(
            (self.HEIGHT, self.WIDTH, 3),
            dtype=np.uint8,
        )

        self.message = Image()
        self.message.height = self.HEIGHT
        self.message.width = self.WIDTH
        self.message.encoding = "bgr8"
        self.message.is_bigendian = 0
        self.message.step = self.WIDTH * 3
        self.message.header.frame_id = "camera"

        self.frame_count = 0
        self.last_log_time = time.perf_counter()

        # 每 0.1 秒执行一次，目标频率为 10 Hz。
        self.timer = self.create_timer(0.1, self.publish_image)

        self.get_logger().info(
            "camera_node started: 640x480, target 10 Hz"
        )

    def update_position(self):
        # 偶尔改变移动方向。
        if self.random.random() < 0.05:
            self.dx = float(self.random.choice([-3, -2, 2, 3]))
            self.dy = float(self.random.choice([-2, -1, 1, 2]))

        self.x += self.dx
        self.y += self.dy

        # 碰到图像边界时反弹，保证整个圆都在有效范围内。
        if self.x < self.RADIUS:
            self.x = float(self.RADIUS)
            self.dx = abs(self.dx)
        elif self.x > self.WIDTH - self.RADIUS:
            self.x = float(self.WIDTH - self.RADIUS)
            self.dx = -abs(self.dx)

        if self.y < self.RADIUS:
            self.y = float(self.RADIUS)
            self.dy = abs(self.dy)
        elif self.y > self.HEIGHT - self.RADIUS:
            self.y = float(self.HEIGHT - self.RADIUS)
            self.dy = -abs(self.dy)

    def publish_image(self):
        self.update_position()

        # 清空为黑色背景。
        self.frame.fill(0)

        # BGR 蓝色为 (255, 0, 0)，-1 表示实心圆。
        cv2.circle(
            self.frame,
            (int(self.x), int(self.y)),
            self.RADIUS,
            (255, 0, 0),
            thickness=-1,
        )

        self.message.data = self.frame.tobytes()
        self.message.header.stamp = self.get_clock().now().to_msg()
        self.publisher.publish(self.message)

        self.frame_count += 1
        current_time = time.perf_counter()
        elapsed = current_time - self.last_log_time

        # 每约 5 秒打印一次节点内部发布频率。
        if elapsed >= 5.0:
            internal_rate = self.frame_count / elapsed
            self.get_logger().info(
                f"internal publish rate: {internal_rate:.2f} Hz, "
                f"x={self.x:.1f}, y={self.y:.1f}"
            )
            self.frame_count = 0
            self.last_log_time = current_time


def main(args=None):
    rclpy.init(args=args)
    node = CameraNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()