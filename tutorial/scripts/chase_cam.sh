#!/usr/bin/env bash
# Make the Gazebo GUI camera chase a model and keep looking at it.
# Usage: ./chase_cam.sh [model] [back] [side] [up]
# Offsets are in metres, in the model's own frame (x forward, y left, z up).
# Note: in FOLLOW_LOOK_AT, track_pgain drives how tightly the camera follows
# and follow_pgain how fast it turns to look (Harmonic swaps them).
MODEL=${1:-iris_with_gimbal}
X=${2:--1.0}
Y=${3:--1.8}
Z=${4:-0.6}
gz topic -t /gui/track -m gz.msgs.CameraTrack -p "track_mode: FOLLOW_LOOK_AT, \
follow_target: {name: \"$MODEL\"}, track_target: {name: \"$MODEL\"}, \
follow_offset: {x: $X, y: $Y, z: $Z}, follow_pgain: 0.6, track_pgain: 0.9"
echo "Camera now chasing $MODEL"
