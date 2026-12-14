import math
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import LaserScan
from std_msgs.msg import String  # 1. Wymagany import


class FossbotLidarNode(Node):
    def __init__(self):
        super().__init__('fossbot_lidar_node')

        # Subskrypcja tematu /scan
        self.subscriber = self.create_subscription(
            LaserScan,
            '/scan',
            self.scan_callback,
            10
        )

        # 2. Utworzenie obiektu Publishera
        self.publisher = self.create_publisher(
            String,
            '/lidar_status',
            10
        )

    def scan_callback(self, msg):
        min_distance = min(msg.ranges)
        status_msg = String()

        # Logika sprawdzenia zasięgu
        if math.isinf(min_distance) or min_distance >= msg.range_max:
            text = 'Brak przeszkody w zasięgu czujnika'
        else:
            text = f'Minimalna odległość: {min_distance:.2f} m'

        # Wyświetlanie w logach
        self.get_logger().info(text)

        # 3. Przypisanie danych i FIZYCZNE wysłanie wiadomości
        status_msg.data = text
        self.publisher.publish(status_msg)


def main(args=None):
    rclpy.init(args=args)
    node = FossbotLidarNode()
    rclpy.spin(node)
    node.destroy_node()
    rclpy.shutdown()


if __name__ == '__main__':
    main()