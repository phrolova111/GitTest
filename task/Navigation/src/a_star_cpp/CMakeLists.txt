cmake_minimum_required(VERSION 3.8)
project(a_star_cpp)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(nav_msgs REQUIRED)
find_package(geometry_msgs REQUIRED)

# C++ A* 核心算法库。
add_library(a_star_planner
  src/a_star_planner.cpp
)

target_include_directories(a_star_planner PUBLIC
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>
)

target_compile_features(a_star_planner PUBLIC cxx_std_17)

# ROS2 规划节点。
add_executable(planner_node
  src/planner_node.cpp
)

target_link_libraries(planner_node
  a_star_planner
)

ament_target_dependencies(planner_node
  rclcpp
  nav_msgs
  geometry_msgs
)

install(TARGETS
  planner_node
  DESTINATION lib/${PROJECT_NAME}
)

install(DIRECTORY
  include/
  DESTINATION include
)

install(DIRECTORY
  launch/
  DESTINATION share/${PROJECT_NAME}
)

ament_package()
