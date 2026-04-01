# agri-nav-lab

Main repository for reproducible experiments with agricultural navigation algorithms.

Current pilot stack:
- VINS-Fusion
- Rosario Dataset v2
- stereo + IMU pipeline
- containerized ROS workflow

Project structure:
- `docker/` container definitions
- `compose/` run configurations
- `third_party/` external repositories
- `configs/` algorithm and dataset configs
- `scripts/` build, dataset, run, and evaluation scripts
- `data/` raw and prepared datasets
- `results/` experiment outputs
- `docs/` working notes

First target result:
Run VINS-Fusion inside a container on one Rosario v2 sequence and save trajectory, logs, and basic evaluation artifacts.
