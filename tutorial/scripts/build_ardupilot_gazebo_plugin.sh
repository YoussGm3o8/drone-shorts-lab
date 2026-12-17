#!/bin/bash
# ardupilot_gazebo plugin against Gazebo Harmonic (built into /opt/gz by build_gazebo_harmonic_opt.sh)
set -e
sudo apt install -y rapidjson-dev libopencv-dev libgstreamer1.0-dev libgstreamer-plugins-base1.0-dev \
  gstreamer1.0-plugins-bad gstreamer1.0-libav gstreamer1.0-gl
cd ~ && [ -d ardupilot_gazebo ] || git clone https://github.com/ArduPilot/ardupilot_gazebo
cd ardupilot_gazebo && mkdir -p build && cd build
export GZ_VERSION=harmonic CMAKE_PREFIX_PATH=${GZ_PREFIX:-/opt/gz} PKG_CONFIG_PATH=${GZ_PREFIX:-/opt/gz}/lib/pkgconfig
cmake .. -DCMAKE_BUILD_TYPE=RelWithDebInfo && make -j2
