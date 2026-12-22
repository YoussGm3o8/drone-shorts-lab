#!/bin/bash
# The exact flight commands behind the round 9 shorts. Each writes runs/<tag>/flight.BIN.
set -e
cd "$(dirname "$0")"
python flights/fly_autorot.py
python flights/fly_zigzag.py
python flights/fly_maze.py
python flights/fly_sailboat.py
python flights/fly_blimp.py
python flights/fly_balancebot.py
python flights/fly_tiltrotor.py
python flights/fly_sub.py
python flights/fly_soaring.py
TAG=balloon_18000 python flights/fly_balloon.py 18000
