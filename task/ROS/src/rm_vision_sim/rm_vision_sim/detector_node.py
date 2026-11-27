# 检测模拟图像中的蓝色圆，并发布圆心坐标

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge
from geometry_msgs.msg import PointStamped
from rclpy.node import Node
from sensor_msgs.msg import Image


class DetectorNode(Node):
    MIN_CONTOUR_AREA = 20.0

    def __init__(self):
        super().__init__("detector_node")

        self.bridge = CvBridge()

        self.subscription = self.create_subscription(
            Image,
            "/image_raw",
            self.image_callback,
            10,
        )

        self.publisher = self.create_publisher(
            PointStamped,
            "/target_position",
            10,
        )

        self.get_logger().info("detector_node started")

    def image_callback(self, image_message: Image):
        try:
            # ROS2 图像消息转换为 OpenCV BGR 图像。
            bgr_image = self.bridge.imgmsg_to_cv2(
                image_message,
                desired_encoding="bgr8",
            )
        except Exception as error:
            self.get_logger().error(
                f"cv_bridge conversion failed: {error}"
            )
            return

        # OpenCV 颜色检测更适合使用 HSV。
        hsv_image = cv2.cvtColor(bgr_image, cv2.COLOR_BGR2HSV)
        lower_blue = np.array([100, 100, 80], dtype=np.uint8)
        upper_blue = np.array([140, 255, 255], dtype=np.uint8)
        blue_mask = cv2.inRange(hsv_image, lower_blue, upper_blue)

        # 去除零散噪点。
        kernel = np.ones((3, 3), dtype=np.uint8)
        blue_mask = cv2.morphologyEx(
            blue_mask,
            cv2.MORPH_OPEN,
            kernel,
        )
        blue_mask = cv2.morphologyEx(
            blue_mask,
            cv2.MORPH_CLOSE,
            kernel,
        )

        contours, _ = cv2.findContours(
            blue_mask,
            cv2.RETR_EXTERNAL,
            cv2.CHAIN_APPROX_SIMPLE,
        )

        if not contours:
            return

        largest_contour = max(
            contours,
            key=cv2.contourArea,
        )

        if cv2.contourArea(largest_contour) < self.MIN_CONTOUR_AREA:
            return

        moments = cv2.moments(largest_contour)

        if moments["m00"] == 0:
            return

        center_x = moments["m10"] / moments["m00"]
        center_y = moments["m01"] / moments["m00"]

        target_message = PointStamped()
        target_message.header.stamp = image_message.header.stamp
        target_message.header.frame_id = image_message.header.frame_id
        target_message.point.x = float(center_x)
        target_message.point.y = float(center_y)
        target_message.point.z = 0.0

        self.publisher.publish(target_message)


def main(args=None):
    rclpy.init(args=args)
    node = DetectorNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()