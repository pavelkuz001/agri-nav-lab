# LIO-SAM + Walking Dataset Vertical Slice

## Goal

Build a fully reproducible first vertical slice for LiDAR-IMU odometry and mapping with LIO-SAM:
- containerized ROS environment
- official LIO-SAM sample dataset
- automatic smoke test pipeline
- saved odometry output
- saved logs
- runtime measurement

## Scope of this vertical slice

This slice covers only:
- LIO-SAM
- official sample dataset from the LIO-SAM project
- Walking sequence
- LiDAR + IMU mode
- automatic execution inside Docker
- basic odometry export

This slice does not yet cover:
- farm-specific datasets
- GREENBOT or Rosario v2
- quantitative accuracy benchmarking against ground truth
- repeated multi-sequence evaluation
- parameter tuning beyond the official sample setup
- map quality evaluation

## Why this dataset was selected

We initially considered a farm-specific LiDAR-IMU vertical slice, but the available candidate datasets were not practical for a fast and reliable second slice:

- Rosario v2 required very large downloads from an unstable source
- the inspected GREENBOT bag available to us exposed stereo image topics only and was not directly usable as a LiDAR-IMU ROS bag for LIO-SAM

To avoid blocking the project on dataset access issues, we switched to the official sample dataset recommended by the LIO-SAM repository.

This choice gave us:
- a known compatible dataset
- a faster path to a working LiDAR-IMU baseline
- a cleaner second vertical slice before returning to domain-specific agricultural datasets

## Dataset used

Dataset:
- official LIO-SAM sample dataset
- sequence: Walking

Local bag file:
- `data/raw/lio_sam_official/walking/base/walking_dataset.bag`

Bag summary:
- duration: 655 seconds
- size: 3.7 GB
- messages: 689090

Relevant topics found in the bag:
- `/points_raw` — `sensor_msgs/PointCloud2`
- `/imu_correct` — `sensor_msgs/Imu`
- `/imu_raw` — `sensor_msgs/Imu`

Other topics also present:
- `/gx5/gps/fix`
- `/gx5/nav/odom`
- `/velodyne_packets`

For this vertical slice, the selected runtime topics were:
- LiDAR: `/points_raw`
- IMU: `/imu_correct`

## External code

LIO-SAM is included as a git submodule:

`third_party/LIO-SAM`

The catkin workspace uses a symlink:

`catkin_ws/src/LIO-SAM -> ../../third_party/LIO-SAM`

VINS-Fusion remains present in the same workspace from the previous vertical slice, but this slice uses only LIO-SAM.

## Container setup

A dedicated Docker image was created for this vertical slice:

- `docker/lio_sam/Dockerfile`
- `compose/docker-compose.lio-sam.yml`

Base image:
- `osrf/ros:melodic-desktop-full`

Main additions compared with the previous VINS-Fusion image:
- GTSAM
- ROS packages required by LIO-SAM
- the same Ceres installation was kept so the mixed workspace remains buildable

Important dependencies included in the image:
- `libgtsam-dev`
- `libgtsam-unstable-dev`
- `ros-melodic-navigation`
- `ros-melodic-robot-localization`
- `ros-melodic-robot-state-publisher`
- `libboost-timer-dev`

Ceres was still built inside the image with limited parallelism:

```text
make -j2
```

This was kept because the machine had already shown memory sensitivity during previous builds.

## Local configuration used

A local LIO-SAM config was created in the project:

`configs/lio_sam/walking/params.yaml`

This was done to avoid editing files inside `third_party/LIO-SAM`.

The following changes were applied relative to the default LIO-SAM config:

- `pointCloudTopic: "points_raw"`
- `imuTopic: "imu_correct"`
- `extrinsicRot` set to identity
- `extrinsicRPY` set to identity

This matches the official sample dataset setup expected by the LIO-SAM documentation.

## Custom launch file

A project-local launch file was created:

`launch/lio_sam/walking_smoke_test.launch`

This launch file:
- loads the local config from `configs/lio_sam/walking/params.yaml`
- starts the core LOAM modules
- starts the robot state publisher
- avoids relying on the default launch file that loads the package-internal config

## Build process

The workspace was built inside the dedicated LIO-SAM container with:

```bash
catkin_make -j1 -l1
```

The build completed successfully.

Main LIO-SAM executables built:
- `lio_sam_imageProjection`
- `lio_sam_featureExtraction`
- `lio_sam_imuPreintegration`
- `lio_sam_mapOptmization`

There were warnings during configuration and compilation, including:
- GTSAM export warnings in `catkin_package`
- some VTK imported target warnings
- normal compile warnings from PCL and other packages

These warnings did not block the build.

## Manual smoke test that was verified

A manual smoke test was completed before automation.

The verified sequence was:

1. start the LIO-SAM container
2. source ROS and the workspace
3. start `roscore`
4. launch the custom `walking_smoke_test.launch`
5. play `walking_dataset.bag`
6. confirm that LIO-SAM publishes odometry and path topics

Confirmed runtime outputs included:
- `/lio_sam/mapping/odometry`
- `/lio_sam/mapping/path`

Example result:
- odometry messages were published with valid pose estimates
- path messages accumulated a trajectory over time

This confirmed that the full LiDAR + IMU processing chain was active.

## Automated pipeline

The automated run script for this slice is:

`scripts/run/run_lio_sam_walking_smoke_test.sh`

This script performs the following steps:

1. creates and cleans result folders
2. starts the dedicated LIO-SAM container
3. starts `roscore`
4. starts the custom LIO-SAM launch file
5. starts `rostopic echo -p /lio_sam/mapping/odometry`
6. plays the walking bag
7. measures runtime
8. saves odometry output and logs
9. writes run status
10. shuts down the container automatically

## Result artifacts produced

The automated run writes to:

`results/lio_sam/walking/`

Main artifacts:
- `odometry.csv`
- `runtime_seconds.txt`
- `run_status.txt`
- `logs/roscore.log`
- `logs/lio_sam_launch.log`
- `logs/rosbag_play.log`
- `logs/odometry_echo.log`

## Current measured result

Measured values for the full automated run:

- `run_status`: `ok`
- `runtime_seconds`: `659`
- `odometry.csv` rows: `3250`

Artifact sizes observed:
- `odometry.csv`: about 1.5 MB
- `rosbag_play.log`: about 25 MB

This confirms that the full bag replay completed and that odometry was exported continuously during the run.

## What this vertical slice proves

This slice proves that we can reproducibly run a LiDAR-IMU localization and mapping pipeline in Docker on the local machine using LIO-SAM.

More specifically, it proves that:
- the official LIO-SAM sample bag is accessible and usable
- the dedicated Docker image can be built successfully
- the catkin workspace builds successfully with LIO-SAM present
- a custom project-local config can be used instead of editing package defaults
- the bag can be replayed end-to-end
- LIO-SAM publishes odometry and trajectory topics
- the automatic run pipeline can save reproducible output artifacts

## What this slice does not prove yet

This slice does not yet prove:
- quantitative localization accuracy
- map accuracy
- robustness across multiple datasets
- suitability for agricultural deployment
- compatibility with sparse-infrastructure GNSS-denied farm scenarios

This is still a baseline technical vertical slice, not a final navigation evaluation.

## Main practical lessons from this slice

1. A clean official sample dataset is the fastest way to validate a new SLAM stack.
2. It is better to separate Docker environments for different vertical slices.
3. Local project configs are safer than editing package defaults in `third_party`.
4. Full automatic replay and artifact capture should be implemented as early as possible.
5. Dataset access and format compatibility should be checked before investing in domain-specific integration.
6. For LIO-SAM, verifying the actual bag topics is essential before attempting a farm-specific slice.

## Repository structure used in this slice

```text
agri-nav-lab/
├── compose/
│   └── docker-compose.lio-sam.yml
├── configs/
│   └── lio_sam/
│       └── walking/
│           └── params.yaml
├── data/
│   └── manifests/
│       └── lio_sam_official_sample.yaml
├── docker/
│   └── lio_sam/
│       └── Dockerfile
├── launch/
│   └── lio_sam/
│       └── walking_smoke_test.launch
├── scripts/
│   └── run/
│       └── run_lio_sam_walking_smoke_test.sh
├── third_party/
│   └── LIO-SAM/
├── catkin_ws/
│   └── src/
│       └── LIO-SAM -> ../../third_party/LIO-SAM
├── data/
│   └── raw/
│       └── lio_sam_official/
│           └── walking/
│               └── base/
│                   └── walking_dataset.bag
└── results/
    └── lio_sam/
        └── walking/
```

## How to run this slice again

### 1. Build the container

```bash
docker compose -f compose/docker-compose.lio-sam.yml build
```

### 2. Run the full smoke test

```bash
./scripts/run/run_lio_sam_walking_smoke_test.sh
```

### 3. Inspect the results

```bash
ls -lh results/lio_sam/walking
ls -lh results/lio_sam/walking/logs
cat results/lio_sam/walking/run_status.txt
cat results/lio_sam/walking/runtime_seconds.txt
head -n 5 results/lio_sam/walking/odometry.csv
```

## Next logical steps

After this slice, the most logical next steps are:

1. add a lightweight evaluation script for basic odometry statistics
2. save additional trajectory outputs in a simpler comparison format
3. test another official LIO-SAM sample dataset
4. return to a farm-specific LiDAR-IMU dataset only after format compatibility is confirmed
5. later compare this LiDAR-IMU baseline with the earlier VINS-Fusion visual-inertial baseline

## Final status of this slice

Status:
- completed as a working technical baseline

Completion level:
- dataset verified
- environment built
- package built
- manual smoke test verified
- automated smoke test verified
- artifacts saved
- documentation prepared
