#!/bin/bash
set -e

source /opt/ros/melodic/setup.bash

if [ -f /workspace/catkin_ws/devel/setup.bash ]; then
    source /workspace/catkin_ws/devel/setup.bash
fi

exec "$@"
