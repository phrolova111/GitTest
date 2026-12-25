#include "a_star_cpp/a_star_planner.hpp"

#include <algorithm>
#include <cmath>
#include <cstdint>
#include <functional>
#include <optional>
#include <utility>
#include <vector>

#include "geometry_msgs/msg/pose_stamped.hpp"
#include "geometry_msgs/msg/pose_with_covariance_stamped.hpp"
#include "nav_msgs/msg/occupancy_grid.hpp"
#include "nav_msgs/msg/path.hpp"
#include "rclcpp/qos.hpp"
#include "rclcpp/rclcpp.hpp"

namespace a_star_cpp
{

class PlannerNode : public rclcpp::Node
{
public:
  PlannerNode()
  : rclcpp::Node("planner_node")
  {
    robot_radius_ =
      declare_parameter<double>(
        "robot_radius",
        0.0
      );

    occupied_threshold_ =
      declare_parameter<int>(
        "occupied_threshold",
        50
      );

    unknown_as_occupied_ =
      declare_parameter<bool>(
        "unknown_as_occupied",
        true
      );

    force_boundary_walls_ =
      declare_parameter<bool>(
        "force_boundary_walls",
        true
      );

    replan_on_map_update_ =
      declare_parameter<bool>(
        "replan_on_map_update",
        false
      );

    rclcpp::QoS map_qos(1);
    map_qos.reliable();
    map_qos.transient_local();

    map_subscription_ =
      create_subscription<
        nav_msgs::msg::OccupancyGrid
      >(
        "map",
        map_qos,
        std::bind(
          &PlannerNode::map_callback,
          this,
          std::placeholders::_1
        )
      );

    start_subscription_ =
      create_subscription<
        geometry_msgs::msg::PoseStamped
      >(
        "start",
        10,
        std::bind(
          &PlannerNode::start_callback,
          this,
          std::placeholders::_1
        )
      );

    initial_pose_subscription_ =
      create_subscription<
        geometry_msgs::msg::PoseWithCovarianceStamped
      >(
        "initialpose",
        10,
        std::bind(
          &PlannerNode::initial_pose_callback,
          this,
          std::placeholders::_1
        )
      );

    goal_subscription_ =
      create_subscription<
        geometry_msgs::msg::PoseStamped
      >(
        "goal",
        10,
        std::bind(
          &PlannerNode::goal_callback,
          this,
          std::placeholders::_1
        )
      );

    path_publisher_ =
      create_publisher<
        nav_msgs::msg::Path
      >(
        "path",
        10
      );

    RCLCPP_INFO(
      get_logger(),
      "C++ A* planner node started"
    );
  }

private:
  void map_callback(
    const nav_msgs::msg::OccupancyGrid & message
  )
  {
    const bool first_map = !map_message_.has_value();
    map_message_ = message;

    if (first_map || replan_on_map_update_) {
      plan_current_request();
    }
  }

  void start_callback(
    const geometry_msgs::msg::PoseStamped & message
  )
  {
    start_pose_ = message;
    plan_current_request();
  }

  void initial_pose_callback(
    const geometry_msgs::msg::PoseWithCovarianceStamped &
      message
  )
  {
    geometry_msgs::msg::PoseStamped start_message;

    start_message.header =
      message.header;
    start_message.pose =
      message.pose.pose;

    start_pose_ = start_message;
    plan_current_request();
  }

  void goal_callback(
    const geometry_msgs::msg::PoseStamped & message
  )
  {
    goal_pose_ = message;
    plan_current_request();
  }

  GridMap build_grid_map(
    const nav_msgs::msg::OccupancyGrid & message
  ) const
  {
    GridMap grid;

    grid.width =
      static_cast<int>(message.info.width);
    grid.height =
      static_cast<int>(message.info.height);
    grid.resolution =
      message.info.resolution;
    grid.origin_x =
      message.info.origin.position.x;
    grid.origin_y =
      message.info.origin.position.y;

    const std::size_t expected_size =
      static_cast<std::size_t>(grid.width) *
      static_cast<std::size_t>(grid.height);

    if (
      grid.width <= 0 ||
      grid.height <= 0 ||
      message.data.size() != expected_size
    ) {
      return grid;
    }

    grid.occupied.assign(
      expected_size,
      0
    );

    for (int y = 0; y < grid.height; ++y) {
      for (int x = 0; x < grid.width; ++x) {
        const int index =
          y * grid.width + x;

        const int value =
          static_cast<int>(
            message.data[index]
          );

        bool occupied = false;

        if (value < 0) {
          occupied = unknown_as_occupied_;
        } else {
          occupied =
            value >= occupied_threshold_;
        }

        if (
          force_boundary_walls_ &&
          (
            x == 0 ||
            y == 0 ||
            x == grid.width - 1 ||
            y == grid.height - 1
          )
        ) {
          occupied = true;
        }

        grid.occupied[index] =
          occupied ? 1 : 0;
      }
    }

    if (
      robot_radius_ > 0.0 &&
      grid.resolution > 0.0
    ) {
      const int radius_cells =
        static_cast<int>(
          std::ceil(
            robot_radius_ /
            grid.resolution
          )
        );

      const std::vector<std::uint8_t>
        original = grid.occupied;

      const int radius_squared =
        radius_cells * radius_cells;

      for (int y = 0; y < grid.height; ++y) {
        for (int x = 0; x < grid.width; ++x) {
          if (
            original[grid.index(x, y)] == 0
          ) {
            continue;
          }

          for (
            int dy = -radius_cells;
            dy <= radius_cells;
            ++dy
          ) {
            for (
              int dx = -radius_cells;
              dx <= radius_cells;
              ++dx
            ) {
              if (
                dx * dx + dy * dy >
                radius_squared
              ) {
                continue;
              }

              const int nx = x + dx;
              const int ny = y + dy;

              if (grid.contains(nx, ny)) {
                grid.occupied[
                  grid.index(nx, ny)
                ] = 1;
              }
            }
          }
        }
      }
    }

    return grid;
  }

  void plan_current_request()
  {
    if (
      !map_message_.has_value() ||
      !start_pose_.has_value() ||
      !goal_pose_.has_value()
    ) {
      return;
    }

    GridMap grid =
      build_grid_map(*map_message_);

    if (
      grid.width <= 0 ||
      grid.height <= 0 ||
      grid.occupied.empty()
    ) {
      RCLCPP_WARN(
        get_logger(),
        "OccupancyGrid data is invalid"
      );
      publish_empty_path();
      return;
    }

    Point start_point;
    start_point.x =
      start_pose_->pose.position.x;
    start_point.y =
      start_pose_->pose.position.y;

    Point goal_point;
    goal_point.x =
      goal_pose_->pose.position.x;
    goal_point.y =
      goal_pose_->pose.position.y;

    AStarPlanner planner(std::move(grid));

    const std::vector<Point> path =
      planner.plan(
        start_point,
        goal_point
      );

    if (path.empty()) {
      RCLCPP_WARN(
        get_logger(),
        "No valid path found"
      );
      publish_empty_path();
      return;
    }

    nav_msgs::msg::Path path_message;
    path_message.header.stamp =
      now();
    path_message.header.frame_id =
      map_message_->header.frame_id.empty()
      ? "map"
      : map_message_->header.frame_id;

    path_message.poses.reserve(
      path.size()
    );

    for (const Point & point : path) {
      geometry_msgs::msg::PoseStamped pose;

      pose.header =
        path_message.header;
      pose.pose.position.x =
        point.x;
      pose.pose.position.y =
        point.y;
      pose.pose.position.z =
        0.0;
      pose.pose.orientation.x =
        0.0;
      pose.pose.orientation.y =
        0.0;
      pose.pose.orientation.z =
        0.0;
      pose.pose.orientation.w =
        1.0;

      path_message.poses.push_back(
        pose
      );
    }

    path_publisher_->publish(
      path_message
    );

    RCLCPP_INFO(
      get_logger(),
      "Path planned with %zu poses",
      path_message.poses.size()
    );
  }

  void publish_empty_path()
  {
    nav_msgs::msg::Path message;

    message.header.stamp =
      now();
    message.header.frame_id =
      (
        map_message_.has_value() &&
        !map_message_->header.frame_id.empty()
      )
      ? map_message_->header.frame_id
      : "map";

    path_publisher_->publish(message);
  }

  double robot_radius_{0.0};
  int occupied_threshold_{50};
  bool unknown_as_occupied_{true};
  bool force_boundary_walls_{true};
  bool replan_on_map_update_{false};

  std::optional<nav_msgs::msg::OccupancyGrid>
    map_message_;
  std::optional<geometry_msgs::msg::PoseStamped>
    start_pose_;
  std::optional<geometry_msgs::msg::PoseStamped>
    goal_pose_;

  rclcpp::Subscription<
    nav_msgs::msg::OccupancyGrid
  >::SharedPtr map_subscription_;

  rclcpp::Subscription<
    geometry_msgs::msg::PoseStamped
  >::SharedPtr start_subscription_;

  rclcpp::Subscription<
    geometry_msgs::msg::PoseWithCovarianceStamped
  >::SharedPtr initial_pose_subscription_;

  rclcpp::Subscription<
    geometry_msgs::msg::PoseStamped
  >::SharedPtr goal_subscription_;

  rclcpp::Publisher<
    nav_msgs::msg::Path
  >::SharedPtr path_publisher_;
};

}  // namespace a_star_cpp

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);

  rclcpp::spin(
    std::make_shared<
      a_star_cpp::PlannerNode
    >()
  );

  rclcpp::shutdown();
  return 0;
}
