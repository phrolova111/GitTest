#!/usr/bin/env bash
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

source /opt/ros/humble/setup.bash
export RMW_IMPLEMENTATION=rmw_cyclonedds_cpp

colcon build --symlink-install --packages-select rm_vision_sim
source install/setup.bash

exec ros2 launch rm_vision_sim tracking_sim.launch.py