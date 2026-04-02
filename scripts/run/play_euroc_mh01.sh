#!/usr/bin/env bash
set -euo pipefail

source /opt/ros/melodic/setup.bash
source /workspace/catkin_ws/devel/setup.bash

rosbag play /workspace/data/raw/euroc/machine_hall/MH_01_easy/MH_01_easy.bag
