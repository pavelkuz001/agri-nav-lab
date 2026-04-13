# CitrusFarm + LIO-SAM Vertical Slice

## Goal

Build the first agricultural LiDAR-IMU baseline for `LIO-SAM` on the `CitrusFarm` dataset and evaluate it against provided ground truth.

## Dataset

Dataset:
- `CitrusFarm`
- source: `https://github.com/UCR-Robotics/Citrus-Farm-Dataset`

Selected sequence:
- `01_13B_Jackal`

Selected segment:
- `base_2023-07-18-14-44-35_2.bag`

Ground truth:
- `data/raw/citrus_farm/01_13B_Jackal/ground_truth/gt.csv`
- `data/raw/citrus_farm/01_13B_Jackal/ground_truth/gt.bag`

## Why this dataset was chosen

`CitrusFarm` is an agricultural dataset recorded in citrus orchard conditions and contains:
- LiDAR
- IMU
- GPS-RTK
- ground-truth trajectory

This makes it a strong candidate for evaluating `LIO-SAM` in a domain closer to the target research setting.

## Raw data inspection

The selected bag segment contains:
- `/velodyne_points`
- `/microstrain/imu/data`
- `/piksi/navsatfix_best_fix`

The point cloud includes:
- `x`
- `y`
- `z`
- `intensity`
- `ring`

Detected LiDAR configuration:
- `sensor: velodyne`
- `N_SCAN: 16`

Ground truth topic:
- `/gps/fix/odometry`

## Main compatibility issues found

Two critical problems were identified in the raw data:

1. The point cloud does not contain per-point timestamp information.
   - As a result, `LIO-SAM` disables `deskew`.
   - The system therefore runs in a degraded LiDAR mode.

2. The IMU stream `/microstrain/imu/data` contains many duplicated timestamps.
   - This causes the IMU preintegration module to fail with:
     - `PreintegratedImuMeasurements::integrateMeasurement: dt <= 0`

## Preprocessing

### IMU duplicate diagnosis

We checked the IMU stream and found:
- `imu_total = 44133`
- `header_dup_count = 7698`
- `header_backward_count = 0`

This showed that the main blocking issue was duplicated IMU timestamps.

### Minimal successful preprocessing

A minimal preprocessing step was implemented:

- for all messages in `/microstrain/imu/data`
- replace `msg.header.stamp` with the ROS bag message time `t`

This keeps the full IMU stream but makes the timestamps strictly increasing for `LIO-SAM`.

Output preprocessed bag:
- `data/processed/citrus_farm/01_13B_Jackal/base_2023-07-18-14-44-35_2_imu_retimed.bag`

Preprocessing script:
- `scripts/preprocess/retime_citrusfarm_imu.py`

## Configuration

Dataset-specific configuration:
- `configs/lio_sam/citrusfarm/params.yaml`

Key settings:
- `pointCloudTopic: /velodyne_points`
- `imuTopic: /microstrain/imu/data`
- `gpsTopic: /gps/fix/odometry`
- `sensor: velodyne`
- `N_SCAN: 16`

Launch file:
- `launch/lio_sam/citrusfarm_smoke_test.launch`

## Smoke test

Automated run script:
- `scripts/run/run_lio_sam_citrusfarm_smoke_test.sh`

This script:
1. starts the `LIO-SAM` container
2. launches `LIO-SAM` with the CitrusFarm config
3. replays the preprocessed bag
4. records odometry to CSV
5. stores runtime and logs

Result artifacts:
- `results/citrus_farm/01_13B_Jackal/odometry.csv`
- `results/citrus_farm/01_13B_Jackal/runtime_seconds.txt`
- `results/citrus_farm/01_13B_Jackal/run_status.txt`
- `results/citrus_farm/01_13B_Jackal/logs/`

## Smoke test result

The smoke test completed successfully:
- `run_status = ok`
- `runtime_seconds = 226`
- `odometry.csv` contains `1093` poses

`LIO-SAM` publishes odometry stably at about `5 Hz`.

## Evaluation

Evaluation script:
- `scripts/eval/evaluate_citrusfarm_lio_sam.py`

Ground truth source:
- `gt.csv`

Method:
1. read `LIO-SAM` odometry
2. read ground-truth trajectory
3. interpolate GT to odometry timestamps
4. apply rigid alignment
5. compute absolute trajectory error

## Current metrics

Latest measured metrics:

- `pose_count = 1093`
- `trajectory_duration_s = 220.265`
- `runtime_seconds = 226.000`
- `real_time_factor = 0.975`
- `estimated_pose_rate_hz = 4.962`

Trajectory lengths:
- `estimated_trajectory_length_m = 263.261`
- `gt_trajectory_length_m = 253.356`

Accuracy:
- `ATE RMSE = 0.239 m`
- `ATE mean = 0.231 m`
- `ATE median = 0.227 m`
- `ATE max = 0.548 m`
- `final_position_error = 0.176 m`

## Interpretation

This result shows that `CitrusFarm` is not directly compatible with vanilla `LIO-SAM` in raw form, but becomes usable after minimal IMU timestamp preprocessing.

The main conclusions are:
- the critical blocker was the IMU timestamp issue, not the dataset as a whole
- rewriting IMU timestamps to bag time is sufficient to obtain a stable run
- even with `deskew` disabled, `LIO-SAM` achieves reasonable trajectory accuracy on this agricultural segment

## Current limitations

This baseline still has important limitations:

1. `deskew` is disabled because the point cloud has no per-point timestamp.
2. The current result is based on one segment only.
3. The preprocessing modifies the IMU timestamps, so this is not a pure raw-data run.
4. Accuracy may improve or change if point-time recovery is implemented later.

## Practical outcome

At this stage, the project has a working agricultural `LIO-SAM` baseline on `CitrusFarm` with:
- successful preprocessing
- stable smoke test
- quantitative comparison with ground truth

This is sufficient to justify further experiments on additional segments or improved preprocessing.

## Reproducibility steps

### 1. Prepare IMU-retimed bag

```bash
docker run --rm -v "$PWD/data:/data" -v "$PWD/scripts:/scripts" compose-lio_sam \
  bash -lc 'source /opt/ros/melodic/setup.bash && python /scripts/preprocess/retime_citrusfarm_imu.py \
    --inbag /data/raw/citrus_farm/01_13B_Jackal/base/base_2023-07-18-14-44-35_2.bag \
    --outbag /data/processed/citrus_farm/01_13B_Jackal/base_2023-07-18-14-44-35_2_imu_retimed.bag'