# source this: paths for Gazebo built into /opt/gz and the ardupilot_gazebo plugin
TUT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
GZ_PREFIX=${GZ_PREFIX:-/opt/gz}; PLUGIN=${PLUGIN:-$HOME/ardupilot_gazebo}
export PATH=$GZ_PREFIX/bin:$PATH LD_LIBRARY_PATH=$GZ_PREFIX/lib GZ_CONFIG_PATH=$GZ_PREFIX/share/gz
export GZ_SIM_SYSTEM_PLUGIN_PATH=$PLUGIN/build
export GZ_SIM_RESOURCE_PATH=$TUT/models:$TUT/worlds:$PLUGIN/models:$PLUGIN/worlds
