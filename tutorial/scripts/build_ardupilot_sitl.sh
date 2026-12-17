#!/bin/bash
# ArduPilot SITL, same steps as recordings ch2a/ch2b/ch8a
set -e
cd ~ && [ -d ardupilot ] || git clone --recurse-submodules https://github.com/ArduPilot/ardupilot.git
cd ardupilot
DO_AP_STM_ENV=0 Tools/environment_install/install-prereqs-ubuntu.sh -y
. ~/.profile
./waf configure --board sitl && ./waf copter && ./waf plane
