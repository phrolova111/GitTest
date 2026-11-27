#订阅目标坐标并在终端打印

import rclpy
from geometry_msgs.msg import PointStamped
from rclpy.node import Node


class LoggerNode(Node):
    def __init__(self):
        super().__init__("logger_node")

        self.subscription = self.create_subscription(
            PointStamped,
            "/target_position",
            self.position_callback,
            10,
        )

        self.get_logger().info("logger_node started")

    def position_callback(self, message: PointStamped):
        x = message.point.x
        y = message.point.y

        self.get_logger().info(
            f"Target detected at: [x={x:.1f}, y={y:.1f}]"
        )


def main(args=None):
    rclpy.init(args=args)
    node = LoggerNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()