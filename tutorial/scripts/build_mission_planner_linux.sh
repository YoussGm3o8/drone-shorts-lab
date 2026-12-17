#!/bin/bash
# Real Mission Planner on Linux (Mono), using the repo's own Linux/build.sh. Same steps as recordings/specs/mp.json.
set -e
sudo apt update
sudo apt install -y dotnet-sdk-10.0 mono-devel rsync mono-runtime ca-certificates-mono libgdiplus fonts-dejavu-core \
  libmono-system-windows-forms4.0-cil libmono-system-web-extensions4.0-cil libmono-system-management4.0-cil \
  libmono-system-servicemodel4.0a-cil libmono-system-data-entity4.0-cil libmono-system-net-http4.0-cil libgl1 libgl1-mesa-dri
cd ~ && [ -d MissionPlanner ] || git clone --depth 1 https://github.com/ArduPilot/MissionPlanner.git
cd MissionPlanner && ./Linux/build.sh
echo "run it with: cd ~/MissionPlanner && ./Linux/run.sh"
