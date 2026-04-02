#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/melodic/setup.bash
source /workspace/catkin_ws/devel/setup.bash

rosrun vins vins_node /workspace/catkin_ws/src/VINS-Fusion/config/euroc/euroc_stereo_imu_config.yaml
