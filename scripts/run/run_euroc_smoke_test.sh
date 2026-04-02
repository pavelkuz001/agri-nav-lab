#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
COMPOSE_FILE="$ROOT_DIR/compose/docker-compose.vins.yml"
RESULT_DIR="$ROOT_DIR/results/vins_fusion/euroc_mh01"
LOG_DIR="$RESULT_DIR/logs"
BAG_PATH="/workspace/data/raw/euroc/machine_hall/MH_01_easy/MH_01_easy.bag"

mkdir -p "$RESULT_DIR/pose_graph" "$LOG_DIR"

rm -f "$RESULT_DIR/vio.csv"
rm -f "$RESULT_DIR/runtime_seconds.txt"
rm -f "$RESULT_DIR/run_status.txt"
rm -f "$LOG_DIR/roscore.log" "$LOG_DIR/vins_node.log" "$LOG_DIR/rosbag_play.log"

cleanup() {
    docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "pkill -f roscore || true; pkill -f vins_node || true" >/dev/null 2>&1 || true
    docker compose -f "$COMPOSE_FILE" down >/dev/null 2>&1 || true
}

trap cleanup EXIT

docker compose -f "$COMPOSE_FILE" up -d

for _ in $(seq 1 30); do
    if docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "true" >/dev/null 2>&1; then
        break
    fi
    sleep 1
done

docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && roscore" > "$LOG_DIR/roscore.log" 2>&1 &
sleep 3

for _ in $(seq 1 30); do
    if docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "source /opt/ros/melodic/setup.bash && rostopic list >/dev/null 2>&1"; then
        break
    fi
    sleep 1
done

docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && /workspace/scripts/run/run_vins_euroc_node.sh" > "$LOG_DIR/vins_node.log" 2>&1 &
sleep 5

START_TS="$(date +%s)"

docker compose -f "$COMPOSE_FILE" exec -T vins_fusion bash -lc "source /opt/ros/melodic/setup.bash && source /workspace/catkin_ws/devel/setup.bash && rosbag play $BAG_PATH" > "$LOG_DIR/rosbag_play.log" 2>&1

END_TS="$(date +%s)"
RUNTIME_SECONDS="$((END_TS - START_TS))"

echo "$RUNTIME_SECONDS" > "$RESULT_DIR/runtime_seconds.txt"

if [ -f "$RESULT_DIR/vio.csv" ]; then
    echo "ok" > "$RESULT_DIR/run_status.txt"
else
    echo "failed" > "$RESULT_DIR/run_status.txt"
    exit 1
fi

echo "Run finished"
echo "Result dir: $RESULT_DIR"
echo "Runtime: ${RUNTIME_SECONDS}s"
