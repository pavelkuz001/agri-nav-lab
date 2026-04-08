FROM osrf/ros:melodic-desktop-full

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y \
    git \
    wget \
    curl \
    vim \
    nano \
    unzip \
    software-properties-common \
    python-catkin-tools \
    python-rosdep \
    python-rosinstall \
    python-rosinstall-generator \
    python-wstool \
    build-essential \
    cmake \
    pkg-config \
    libgoogle-glog-dev \
    libatlas-base-dev \
    libsuitesparse-dev \
    libeigen3-dev \
    libboost-timer-dev \
    ros-melodic-navigation \
    ros-melodic-robot-localization \
    ros-melodic-robot-state-publisher \
    && rm -rf /var/lib/apt/lists/*

RUN add-apt-repository -y ppa:borglab/gtsam-release-4.0 && \
    apt-get update && \
    apt-get install -y \
    libgtsam-dev \
    libgtsam-unstable-dev \
    && rm -rf /var/lib/apt/lists/*

RUN if [ ! -f /etc/ros/rosdep/sources.list.d/20-default.list ]; then rosdep init; fi || true
RUN rosdep update || true

WORKDIR /opt
RUN git clone https://github.com/ceres-solver/ceres-solver.git
WORKDIR /opt/ceres-solver
RUN git checkout 1.14.0
RUN mkdir build
WORKDIR /opt/ceres-solver/build
RUN cmake .. -DBUILD_TESTING=OFF -DBUILD_EXAMPLES=OFF
RUN make -j2
RUN make install

WORKDIR /workspace
RUN /bin/bash -lc "source /opt/ros/melodic/setup.bash && mkdir -p catkin_ws/src"
WORKDIR /workspace/catkin_ws

COPY docker/vins_fusion/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
CMD ["bash"]