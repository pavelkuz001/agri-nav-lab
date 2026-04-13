#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/compose/docker-compose.lio-sam.yml"
CONTAINER_NAME="agri-nav-lio-sam"

LAUNCH_FILE="/workspace/launch/lio_sam/citrusfarm_smoke_test.launch"
BAG_PATH="/workspace/data/processed/citrus_farm/01_13B_Jackal/base_2023-07-18-14-44-35_2_imu_retimed.bag"

RESULT_DIR="$ROOT_DIR/results/citrus_farm/01_13B_Jackal"
LOG_DIR="$RESULT_DIR/logs"

mkdir -p "$RESULT_DIR" "$LOG_DIR"

rm -f "$RESULT_DIR/odometry.csv" "$RESULT_DIR/runtime_seconds.txt" "$RESULT_DIR/run_status.txt"
rm -f "$LOG_DIR/roslaunch.log" "$LOG_DIR/rosbag_play.log"

cleanup() {
    docker exec "$CONTAINER_NAME" bash -lc "pkill -f 'roslaunch $LAUNCH_FILE' || true; pkill -f 'rosbag play $BAG_PATH' || true; pkill -f 'rostopic echo -p /lio_sam/mapping/odometry' || true" >/dev/null 2>&1 || true
    docker compose -f "$COMPOSE_FILE" down >/dev/null 2>&1 || true
}
trap cleanup EXIT

docker compose -f "$COMPOSE_FILE" down --remove-orphans >/dev/null 2>&1 || true
docker compose -f "$COMPOSE_FILE" up -d

for _ in $(seq 1 30); do
    if docker exec "$CONTAINER_NAME" bash -lc "true" >/dev/null 2>&1; then
        break
    fi
    sleep 1
done

docker exec "$CONTAINER_NAME" bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && roslaunch $LAUNCH_FILE" > "$LOG_DIR/roslaunch.log" 2>&1 &
sleep 8

START_TS="$(date +%s)"

docker exec "$CONTAINER_NAME" bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && rostopic echo -p /lio_sam/mapping/odometry" > "$RESULT_DIR/odometry.csv" &
ODOM_PID=$!
sleep 2

docker exec "$CONTAINER_NAME" bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && rosbag play $BAG_PATH" > "$LOG_DIR/rosbag_play.log" 2>&1

END_TS="$(date +%s)"
RUNTIME_SECONDS="$((END_TS - START_TS))"
echo "$RUNTIME_SECONDS" > "$RESULT_DIR/runtime_seconds.txt"

sleep 3
kill "$ODOM_PID" >/dev/null 2>&1 || true

if [ -f "$RESULT_DIR/odometry.csv" ] && [ "$(wc -l < "$RESULT_DIR/odometry.csv")" -gt 1 ]; then
    echo "ok" > "$RESULT_DIR/run_status.txt"
else
    echo "failed" > "$RESULT_DIR/run_status.txt"
    exit 1
fi

echo "Run finished"
echo "Result dir: $RESULT_DIR"
echo "Runtime: ${RUNTIME_SECONDS}s"