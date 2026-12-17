#!/usr/bin/env bash
# Build Gazebo Harmonic (gz-sim 8) from source on Ubuntu 24.04.
# Use this only if you can't reach Gazebo's apt server. Otherwise the normal
# install is:  sudo apt-get install gz-harmonic  (see gazebosim.org/docs/harmonic/install_ubuntu)
# Takes 1.5 to 3 hours on a 4-core machine. Installs into ~/gz-harmonic.
set -euo pipefail
PREFIX="$HOME/gz-harmonic"
SRC="$HOME/gz-src"
JOBS="$(nproc)"

echo "== 1/4 build tools and libraries from Ubuntu =="
sudo apt-get update
sudo apt-get install -y build-essential cmake git pkg-config python3-venv curl \
  libfreetype6-dev libfreeimage-dev libzzip-dev libxrandr-dev libxaw7-dev freeglut3-dev \
  libgl1-mesa-dev libegl1-mesa-dev libglu1-mesa-dev rapidjson-dev \
  libprotobuf-dev protobuf-compiler libprotoc-dev libzmq3-dev libsqlite3-dev libtinyxml2-dev \
  libeigen3-dev libgts-dev libavcodec-dev libavformat-dev libavutil-dev libswscale-dev \
  libavdevice-dev uuid-dev libcurl4-openssl-dev libjsoncpp-dev libyaml-dev libzip-dev \
  libdart-all-dev libgflags-dev libwebsockets-dev libspdlog-dev libpython3-dev \
  qtbase5-dev qtdeclarative5-dev qtquickcontrols2-5-dev libqt5charts5-dev \
  qml-module-qtquick2 qml-module-qtquick-controls qml-module-qtquick-controls2 \
  qml-module-qtquick-dialogs qml-module-qtquick-layouts qml-module-qt-labs-folderlistmodel \
  qml-module-qt-labs-settings qml-module-qtgraphicaleffects qml-module-qtquick-window2 \
  qml-module-qtcharts ruby ruby-dev libbullet-dev libode-dev libgdal-dev libassimp-dev \
  libfcl-dev libccd-dev libxi-dev libxmu-dev libcli11-dev

mkdir -p "$SRC" "$PREFIX"
export CMAKE_PREFIX_PATH="$PREFIX" PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig"
export LD_LIBRARY_PATH="$PREFIX/lib" PATH="$PREFIX/bin:$PATH"

echo "== 2/4 ogre-next 2.3 (Gazebo's renderer) =="
cd "$SRC"
[ -d ogre-next ] || git clone --depth 1 -b v2.3.3 https://github.com/OGRECave/ogre-next
cmake -S ogre-next -B ogre-next/build -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$PREFIX" \
  -DOGRE_BUILD_SAMPLES2=OFF -DOGRE_BUILD_TESTS=OFF -DOGRE_BUILD_RENDERSYSTEM_GL3PLUS=ON \
  -DOGRE_BUILD_RENDERSYSTEM_VULKAN=OFF -DOGRE_BUILD_COMPONENT_PLANAR_REFLECTIONS=ON \
  -DOGRE_CONFIG_THREAD_PROVIDER=0 -DOGRE_CONFIG_THREADS=0 -DOGRE_BUILD_COMPONENT_SCENE_FORMAT=ON \
  -DOGRE_FULL_RPATH=ON -DOGRE_USE_NEW_PROJECT_NAME=ON
cmake --build ogre-next/build -j"$JOBS"
cmake --install ogre-next/build

echo "== 3/4 Gazebo Harmonic source =="
[ -f collection-harmonic.yaml ] || curl -fsSLO https://raw.githubusercontent.com/gazebo-tooling/gazebodistro/master/collection-harmonic.yaml
# vcstool reads the list of repos and clones each one at the right branch
[ -x venv/bin/vcs ] || { python3 -m venv venv && venv/bin/pip install -q vcstool "setuptools<81"; }
mkdir -p ws/src && [ -d ws/src/gz-sim ] || venv/bin/vcs import ws/src < collection-harmonic.yaml

echo "== 4/4 build the 15 Gazebo libraries in order =="
for p in gz-cmake gz-utils gz-math gz-tools gz-plugin gz-common gz-msgs sdformat \
         gz-transport gz-fuel-tools gz-physics gz-rendering gz-sensors gz-gui gz-sim; do
  echo "---- $p ----"
  # build and install from inside the build folder (gz-physics installs a link relative to it)
  mkdir -p "ws/build/$p"
  ( cd "ws/build/$p" && \
    cmake "$SRC/ws/src/$p" -DCMAKE_INSTALL_PREFIX="$PREFIX" -DCMAKE_PREFIX_PATH="$PREFIX" \
      -DBUILD_TESTING=OFF -DCMAKE_BUILD_TYPE=Release -DSKIP_PYBIND11=ON -DSKIP_SWIG=ON && \
    make -j"$JOBS" && make install )
done

if ! grep -q gz-harmonic "$HOME/.bashrc"; then
  cat >> "$HOME/.bashrc" <<RC
# Gazebo Harmonic built from source
export PATH="$PREFIX/bin:\$PATH"
export LD_LIBRARY_PATH="$PREFIX/lib:\${LD_LIBRARY_PATH:-}"
export CMAKE_PREFIX_PATH="$PREFIX:\${CMAKE_PREFIX_PATH:-}"
export PKG_CONFIG_PATH="$PREFIX/lib/pkgconfig:\${PKG_CONFIG_PATH:-}"
export GZ_CONFIG_PATH="$PREFIX/share/gz"
RC
fi
echo "Done. Open a new terminal and run:  gz sim shapes.sdf"
