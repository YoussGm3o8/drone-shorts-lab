#!/bin/bash
# Gazebo Harmonic from source into /opt/gz (what was actually built for the tutorial, Dec 17).
# No -D_DEBUG or gz-sensors patch this time; those were only for headless camera frames in the shorts.
set -ex
export DEBIAN_FRONTEND=noninteractive
#apt-get install -y -q build-essential cmake git pkg-config python3-pip python3-venv \
#  libfreetype6-dev libfreeimage-dev libzzip-dev libxrandr-dev libxaw7-dev freeglut3-dev libgl1-mesa-dev libegl1-mesa-dev \
#  libglu1-mesa-dev rapidjson-dev libvulkan-dev glslang-dev glslang-tools libx11-xcb-dev libxcb-randr0-dev libxcb-keysyms1-dev libxcb-icccm4-dev \
#  libprotobuf-dev protobuf-compiler libprotoc-dev libzmq3-dev libsqlite3-dev libtinyxml2-dev libeigen3-dev \
#  libgts-dev libavcodec-dev libavformat-dev libavutil-dev libswscale-dev libavdevice-dev uuid-dev libcurl4-openssl-dev libjsoncpp-dev libyaml-dev libzip-dev \
#  libdart-all-dev libbenchmark-dev libgflags-dev libwebsockets-dev libspdlog-dev libpython3-dev pybind11-dev python3-pybind11 \
#  qtbase5-dev qtdeclarative5-dev qtquickcontrols2-5-dev qml-module-qtquick2 qml-module-qtquick-controls qml-module-qtquick-controls2 \
#  qml-module-qtquick-dialogs qml-module-qtquick-layouts qml-module-qt-labs-folderlistmodel qml-module-qt-labs-settings qml-module-qtgraphicaleffects \
#  qml-module-qtquick-window2 qml-module-qtcharts libqt5charts5-dev qtquickcontrols2-5-dev libqt5core5a ruby ruby-dev libbullet-dev libode-dev \
#  libgdal-dev libassimp-dev libfcl-dev libccd-dev libxi-dev libxmu-dev libcli11-dev xvfb mesa-utils x11-utils xdotool
mkdir -p ${GZSRC:-$HOME/gzsrc} && cd ${GZSRC:-$HOME/gzsrc}
# vcstool is needed (pip install vcstool); the apt deps are the commented block above, run them once with sudo
[ -d gazebodistro ] || git clone --depth 1 https://github.com/gazebo-tooling/gazebodistro
if [ ! -d ogre-next ]; then git clone -q --depth 1 -b v2.3.3 https://github.com/OGRECave/ogre-next; fi
mkdir -p ogre-next/build && cd ogre-next/build
cmake .. -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX=${GZ_PREFIX:-/opt/gz} -DOGRE_BUILD_SAMPLES2=OFF -DOGRE_BUILD_TESTS=OFF \
  -DOGRE_BUILD_RENDERSYSTEM_GL3PLUS=ON -DOGRE_BUILD_RENDERSYSTEM_VULKAN=OFF -DOGRE_BUILD_COMPONENT_PLANAR_REFLECTIONS=ON \
  -DOGRE_CONFIG_THREAD_PROVIDER=0 -DOGRE_CONFIG_THREADS=0 -DOGRE_BUILD_COMPONENT_SCENE_FORMAT=ON -DOGRE_FULL_RPATH=ON -DOGRE_USE_NEW_PROJECT_NAME=ON
make -j4 && make install
cd ${GZSRC:-$HOME/gzsrc} && mkdir -p ws/src && cd ws
[ -d src/gz-sim ] || vcs import src < ../gazebodistro/collection-harmonic.yaml
export CMAKE_PREFIX_PATH=${GZ_PREFIX:-/opt/gz} PKG_CONFIG_PATH=${GZ_PREFIX:-/opt/gz}/lib/pkgconfig
export LD_LIBRARY_PATH=${GZ_PREFIX:-/opt/gz}/lib PATH=${GZ_PREFIX:-/opt/gz}/bin:$PATH
for p in gz-cmake gz-utils gz-math gz-tools gz-plugin gz-common gz-msgs sdformat gz-transport gz-fuel-tools gz-physics gz-rendering gz-sensors gz-gui gz-sim; do
  if [ -f ${GZSRC:-$HOME/gzsrc}/done_$p ]; then continue; fi
  mkdir -p ${GZSRC:-$HOME/gzsrc}/ws/build/$p && cd ${GZSRC:-$HOME/gzsrc}/ws/build/$p
  cmake ${GZSRC:-$HOME/gzsrc}/ws/src/$p -DCMAKE_INSTALL_PREFIX=${GZ_PREFIX:-/opt/gz} -DCMAKE_PREFIX_PATH=${GZ_PREFIX:-/opt/gz} -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release -DSKIP_PYBIND11=ON -DSKIP_SWIG=ON
  make -j4 && make install && touch ${GZSRC:-$HOME/gzsrc}/done_$p
done
echo BUILD_DONE
