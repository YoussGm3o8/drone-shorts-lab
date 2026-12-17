# Where the Gazebo + SITL tutorial stopped (Dec 17, 2026, about 11 PM Toronto)

## Done
- Gazebo Harmonic built from source into /opt/gz (`scripts/build_gazebo_harmonic_opt.sh`).
- ardupilot_gazebo plugin built against it (`scripts/build_ardupilot_gazebo_plugin.sh`).
- ArduPilot SITL: copter and plane built on screen (recordings ch2a, ch2b, ch8a).
- Mission Planner cloned and built on Linux with its own `Linux/build.sh`, runs under Mono (recordings mpa, mpb). HUD works.
- Hexa X model (`scripts/make_multirotor.py`, `models/hexa_orange`, `params/hexa.parm`): armed in GUIDED, climbed to 10 m and held.
- Tiltrotor QuadPlane (`scripts/make_tiltrotor.py`, `models/tiltrotor`, `params/tiltrotor.parm`): VTOL takeoff, transition, full fixed-wing mission, VTOL landing, all in AUTO. `test/tilt_run.sh` reruns it.
  - Fixes that made it fly: CG moved to wing level (x 0.02, z 0.06), faster smaller props (1100 rad/s, area 0.002, cp 0.12), Q_TILT_MAX 30, V-tail incidence a0 -0.06, ruddervator cl -3.
  - Still to tune: elevator sits near full up in cruise, a few transition re-starts in turns.

## Known blockers
- Mission Planner satellite map tiles are blocked by this machine's network, so the map shows errors. Ask Youssef: allow the tile hosts or accept a plain map.
- Showing "Claude designs the tiltrotor" on screen: a nested Claude session can't be recorded here. Options: he records his own prompt, or use this project's real chat and the generated files.

## The commenter's real ask (follow-up reply, Dec 17)
"the basics on how to run it and connect it to ardupilot, connecting a camera, or just for visual flight to see how the drone reacts to different values"
So tomorrow the plan gets re-centered on:
1. Running Gazebo + SITL smoothly (the common reasons it lags or won't connect).
2. Connecting it to ArduPilot (plugin, JSON, env vars) and Mission Planner.
3. Adding a camera and seeing the video stream.
4. Visual flights: change a parameter, fly, see the difference.
Custom airframe and tiltrotor become the later "bonus" part.

## Next, in order
1. Update the plan doc around the commenter's ask.
2. Record chapter 1 Gazebo source build as user pilot (hours of CPU, sped up in the edit).
3. Record plugin build, first flight, camera, parameter demos, hexa, Mission Planner connect, tiltrotor.
4. Screen capture of the Gazebo GUI and Mission Planner on Xvfb.
5. 16:9 edit with captions and voiceover gaps, voiceover script, title, description, chapters, pinned comment, viewer reply.
6. No upload and no comment reply without Youssef's yes.

## Rebuilding from scratch
`scripts/build_ardupilot_sitl.sh`, `scripts/build_gazebo_harmonic_opt.sh`, `scripts/build_ardupilot_gazebo_plugin.sh`, `scripts/build_mission_planner_linux.sh`, then `source test/env.sh`.
Big builds are not in git; these scripts rebuild them.

## Dec 17, 9 AM session
- Plan doc re-centered on the commenter's ask: 9 chapters. 1-7 = build Gazebo, build SITL, connect them, first flight + running smoothly, Mission Planner, camera, change a value. 8-9 = bonus hexa and tiltrotor.
- Tiltrotor now flies a full AUTO mission (VTOL takeoff, transition, 4 waypoints, VTOL land). Fixes are in make_tiltrotor.py and Q_TILT_MAX 30.
- Camera works: iris_runway.sdf (iris_with_gimbal), needs `apt install gstreamer1.0-plugins-ugly gstreamer1.0-libav gstreamer1.0-tools gstreamer1.0-plugins-bad`, then
  `gz topic -t /world/iris_runway/model/iris_with_gimbal/model/gimbal/link/pitch_link/sensor/camera/image/enable_streaming -m gz.msgs.Boolean -p "data: 1"`
  and view with `gst-launch-1.0 udpsrc port=5600 caps="application/x-rtp,media=video,clock-rate=90000,encoding-name=H264" ! rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! autovideosink`.
- Gimbal: add `ardupilot_gazebo/config/gazebo-iris-gimbal.parm` to --defaults, then DO_MOUNT_CONTROL pitch 0 / -45 / -90 works (test/fly_gimbal.py, results/gimbal_45_and_down.jpg).
- Param names in Copter 4.7: ATC_ANGLE_MAX (degrees, not ANGLE_MAX), WP_SPD (m/s, not WPNAV_SPEED).
- Value tests (results/param_tests.txt, test/params_run.sh): rate P 0.45 = hard shaking, roll to 74 deg, sinks to 2 m; 0.6 = flips on takeoff; 0.3 = barely visible. ATC_ANGLE_MAX 10 caps pitch at 10 deg. WP_SPD 15 vs 10 over a 150 m dash = 15 vs 10 m/s.
- Still open: Mission Planner satellite map tiles are blocked on this machine; how the "Claude designs it" segment is shown; recording and edit.
- Map (Dec 17): every map tile server is blocked here, so the map comes from GitHub: NAIP 0.6 m photo of the UC Berkeley campus in opengeos/data. scripts/get_map_from_github.sh cuts it into Mission Planner's cache as the "Custom" map (gmapcache/TileDBv3/en/Custom/z/y/x.jpg). Tested: Mission Planner shows it. Use SITL --home 37.87319,-122.25939,90,0 (Memorial Glade).

## Dec 17, afternoon: all chapters recorded
Every clip is in `recordings/clips/`, and the step file that made it is in `recordings/specs/`.
Re-record any chapter with `python3 tools/screenrec.py recordings/specs/chX.json out.mp4`. It needs an X display (Xvfb :9 + openbox here), xdotool and ffmpeg.
The `.mp4.json` next to each clip lists the time of every typed command and mark. The edit and voiceover are timed from it.

| Clip | What's on screen |
|---|---|
| ch1.mp4 | Gazebo source build (sped up) |
| ch3.mp4 | Gazebo opens, iris on the runway |
| ch4_raw.mp4 | sim_vehicle connects, takeoff 10, land |
| ch4b_raw.mp4 | Running smoothly: the real-time factor, GUI about 12% vs headless `gz sim -s` about 50% on this 4-CPU VM with no GPU |
| ch5_raw.mp4 | Mission Planner on Linux: connect UDP, plan a takeoff + 4 waypoints over Berkeley, write, Mission_Start, RTL |
| ch6_raw.mp4 | Gimbal camera: enable_streaming, gst-launch window, gimbal level / down / 45 |
| ch7_raw.mp4 | Parameters: WP_SPD 10 vs 3, WP_ACC 8 hard lean, ATC_ANGLE_MAX 10 cap, ATC_RAT_PIT/RLL_P 0.45 wobble |
| ch8_raw.mp4 | Bonus tiltrotor: make_tiltrotor.py, Gazebo, ArduPlane quadplane, `wp load missions/tiltrotor_square.txt`, AUTO mission with VTOL takeoff, transition and VTOL landing |

Lessons for re-recording:
- Delete `~/ardupilot/eeprom.bin` before every take. SITL keeps the old mission and params in it.
- Chase camera: `scripts/chase_cam.sh <model> <back> <side> <up>` (Gazebo /gui/track, FOLLOW_LOOK_AT). Run it once the vehicle is up. The right-click Follow in the GUI doesn't climb with the drone.
- Gimbal camera: also send `rc 6 1500` and `rc 8 1500`, or the picture comes out rolled and turned.
- Mission Planner on Linux: after the Takeoff altitude dialog, press Escape and click an empty spot in the waypoint grid, or map clicks won't add waypoints. Arm, then Mission_Start, within 10 s.
- MAVProxy `position X Y Z` in GUIDED flies an offset in the drone's own frame. Handy for the parameter dashes.
