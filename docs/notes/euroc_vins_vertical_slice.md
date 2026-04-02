# EuRoC + VINS-Fusion vertical slice

## Goal

Build a fully reproducible first vertical slice for visual-inertial odometry:

- containerized ROS environment
- VINS-Fusion in catkin workspace
- EuRoC `MH_01_easy` smoke test
- automatic run pipeline
- saved trajectory
- saved logs
- runtime measurement
- basic accuracy metrics against EuRoC ground truth

## Scope of this vertical slice

This slice covers only:

- VINS-Fusion
- EuRoC Machine Hall sequence `MH_01_easy`
- stereo + IMU mode
- automatic execution inside Docker
- basic trajectory evaluation

This slice does not yet cover:

- Rosario v2
- LiDAR-based methods
- AprilTags
- row guidance
- advanced benchmarking
- repeated multi-sequence evaluation

## Repository structure used in this slice

```text
agri-nav-lab/
├── compose/
│   └── docker-compose.vins.yml
├── configs/
│   └── vins_fusion/
│       └── euroc/
│           ├── cam0_mei.yaml
│           ├── cam1_mei.yaml
│           └── euroc_stereo_imu_config.yaml
├── docker/
│   └── vins_fusion/
│       ├── Dockerfile
│       └── entrypoint.sh
├── scripts/
│   ├── dataset/
│   │   └── download_euroc.sh
│   ├── eval/
│   │   └── evaluate_euroc_vins.py
│   └── run/
│       ├── play_euroc_mh01.sh
│       ├── run_euroc_smoke_test.sh
│       └── run_vins_euroc_node.sh
├── third_party/
│   └── VINS-Fusion/
├── catkin_ws/
│   └── src/
│       └── VINS-Fusion -> ../../third_party/VINS-Fusion
├── data/
│   └── raw/
│       └── euroc/
└── results/
    └── vins_fusion/
        └── euroc_mh01/
```

## External code

VINS-Fusion is included as a git submodule:

- `third_party/VINS-Fusion`

The catkin workspace uses a symlink:

- `catkin_ws/src/VINS-Fusion -> ../../third_party/VINS-Fusion`

## Container setup

The container is built from:

- `osrf/ros:melodic-desktop-full`

Main points:

- ROS Melodic
- Ceres 1.14.0 built inside the image
- container configured for persistent execution with `sleep infinity`
- project folders mounted into `/workspace`

Important adaptation:

- Ceres had to be built with reduced parallelism because of memory limits on Mac:
  - `make -j2`

## Dataset used

Dataset:

- EuRoC MAV Dataset
- Machine Hall
- sequence `MH_01_easy`

Files used:

- bag:
  - `data/raw/euroc/machine_hall/MH_01_easy/MH_01_easy.bag`
- ground truth:
  - `data/raw/euroc/machine_hall/MH_01_easy/mav0/state_groundtruth_estimate0/data.csv`

The large Machine Hall archive was downloaded first, then only the needed files were extracted.

## Configuration used

The local VINS-Fusion config for this slice is:

- `configs/vins_fusion/euroc/euroc_stereo_imu_config.yaml`

The run uses:

- IMU topic: `/imu0`
- left image topic: `/cam0/image_raw`
- right image topic: `/cam1/image_raw`

The result path in the config was redirected to:

- `/workspace/results/vins_fusion/euroc_mh01/`

This ensures that `vio.csv` is saved inside the project results directory.

## Build process

The workspace is built inside the container with:

```bash
catkin_make -j1 -l1
```

Reduced parallelism was required because higher parallelism caused compiler processes to be killed by memory limits.

## Manual smoke test that was verified

The following sequence was successfully verified manually:

1. start container
2. start `roscore`
3. start `vins_node`
4. play `MH_01_easy.bag`
5. confirm `/vins_estimator/odometry` is published

This confirmed that:

- the ROS graph starts correctly
- VINS-Fusion reads the EuRoC config
- stereo + IMU input is consumed
- odometry is published

## Automated pipeline

Main run script:

- `scripts/run/run_euroc_smoke_test.sh`

This script:

1. creates or cleans result folders
2. starts the persistent container
3. starts `roscore`
4. starts `vins_node`
5. plays the EuRoC bag
6. measures runtime
7. checks that `vio.csv` was produced
8. saves logs
9. shuts down the container automatically

## Result artifacts produced

The automated run writes to:

- `results/vins_fusion/euroc_mh01/`

Main artifacts:

- `vio.csv`
- `runtime_seconds.txt`
- `run_status.txt`
- `metrics.json`
- `metrics.md`
- `logs/roscore.log`
- `logs/vins_node.log`
- `logs/rosbag_play.log`

## Evaluation method

Evaluation script:

- `scripts/eval/evaluate_euroc_vins.py`

Inputs:

- estimated trajectory from `vio.csv`
- EuRoC ground truth CSV
- measured runtime

Current metric logic:

1. read estimated positions from `vio.csv`
2. read EuRoC ground truth positions
3. interpolate ground truth to VINS timestamps
4. align estimated trajectory to ground truth with rigid SVD alignment
5. compute position errors

Current metrics include:

- pose count
- matched pose count
- trajectory duration
- runtime
- real-time factor
- estimated pose rate
- estimated trajectory length
- ground truth trajectory length
- ATE RMSE
- ATE mean
- ATE median
- ATE max
- final position error

## Current measured result

Measured values for this run:

- `pose_count: 1831`
- `matched_pose_count: 1819`
- `trajectory_duration_s: 181.800`
- `runtime_seconds: 190.000`
- `real_time_factor: 0.957`
- `estimated_pose_rate_hz: 10.006`
- `estimated_trajectory_length_m: 78.107`
- `gt_trajectory_length_m: 80.390`
- `ate_rmse_m: 0.585181`
- `ate_mean_m: 0.492263`
- `ate_median_m: 0.484360`
- `ate_max_m: 1.853936`
- `final_position_error_m: 1.853936`

## Interpretation of the result

This vertical slice is considered successful because:

- the full pipeline is reproducible
- the algorithm builds and runs in Docker on Mac
- trajectory output is saved automatically
- runtime is measured automatically
- accuracy metrics are computed automatically

At the same time, this is only a first baseline:

- the current evaluation is position-only
- only one sequence is used
- only one method is tested
- no repeated runs or robustness study has been performed yet

## Main practical lessons from this slice

1. A vertical slice should be completed end-to-end before adding new methods.
2. Container memory limits matter during Ceres and catkin builds.
3. Results must be written directly into the project results directory.
4. Ground truth handling should be automated early.
5. Automatic scripts save a lot of time compared with manual multi-terminal ROS runs.

## How to run this slice again

### 1. Build the container

```bash
docker compose -f compose/docker-compose.vins.yml build
```

### 2. Run the full smoke test

```bash
./scripts/run/run_euroc_smoke_test.sh
```

### 3. Evaluate the saved trajectory

```bash
python3 scripts/eval/evaluate_euroc_vins.py \
  --vio results/vins_fusion/euroc_mh01/vio.csv \
  --gt data/raw/euroc/machine_hall/MH_01_easy/mav0/state_groundtruth_estimate0/data.csv \
  --runtime results/vins_fusion/euroc_mh01/runtime_seconds.txt \
  --out-json results/vins_fusion/euroc_mh01/metrics.json \
  --out-md results/vins_fusion/euroc_mh01/metrics.md
```
