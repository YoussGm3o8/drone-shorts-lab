# tutorial/

Everything behind the full-length Gazebo Harmonic + ArduPilot SITL + Mission Planner (Linux) tutorial:
the scripts, the raw recordings, the rendered clips and the test logs. Start with STATE.md (where things
stand) and PLAN.md (the video plan).

## What's here

| Folder | What it holds |
| --- | --- |
| `scripts/` | Build scripts: ArduPilot SITL, Gazebo Harmonic from source, the ardupilot_gazebo plugin, Mission Planner on Linux, and `get_map_from_github.sh` (offline satellite map) |
| `models/`, `worlds/`, `params/` | Hexa X (`hexa_orange`) and the tiltrotor QuadPlane, their runway worlds and param files |
| `test/` | `env.sh` (paths), flight tests: `fly_copter.py`, `fly_tilt.py` + `tilt_run.sh`, `fly_params.py` + `params_run.sh`, `fly_gimbal.py` |
| `tools/` | `castrec.py` (records a scripted terminal session), `castrender.py` (renders it to 1080p mp4 with a speed badge), `geotiff_to_mp_tiles.py` (GeoTIFF to Mission Planner map tiles) |
| `recordings/specs/` | The scripts each recording was made from (commands typed on screen) |
| `recordings/casts/` | Raw terminal recordings (asciicast) |
| `recordings/clips/` | Rendered clips (mp4) + `.mp4.json` with the time each command appears, for captions |
| `results/` | Camera and gimbal frames, Mission Planner map test, `param_tests.txt`, and `logs/` from every test flight |

## Clips so far

| Clip | Chapter | Shows |
| --- | --- | --- |
| `ch2a.mp4` | 2. Build ArduPilot SITL | Clone Copter-4.7.3, install prereqs, configure, `./waf copter` |
| `ch2b.mp4` | 2. Build ArduPilot SITL | Second take: configure and build copter |
| `ch8a.mp4` | 9. Tiltrotor | `./waf plane` |
| `mpa.mp4` | 5. Mission Planner | apt install of dotnet + Mono, clone Mission Planner, start of the build |
| `mpb.mp4` | 5. Mission Planner | `./Linux/build.sh` and the result |
| `camera_gimbal_feed.mp4` | 6. Camera | The drone's camera feed over UDP 5600 while the gimbal goes level, 45° and straight down |

## Recreate or tweak

- **A terminal clip:** edit or write a spec in `recordings/specs/`, then
  `python3 tools/castrec.py recordings/specs/ch2b.json my.cast` and
  `python3 tools/castrender.py my.cast my.mp4 --maxwait 5` (needs `pip install pyte pillow` and ffmpeg).
  Long silent stretches are sped up with a visible badge; `--maxwait` sets how long a pause can last.
- **The airframes:** `python3 scripts/make_multirotor.py` and `python3 scripts/make_tiltrotor.py` regenerate
  `models/`. Change arm length, rotor speed, CG or tilt limits there, then fly with `test/tilt_run.sh`.
- **Value tests:** `test/params_run.sh mytest ATC_RAT_PIT_P=0.45 ATC_RAT_RLL_P=0.45`
  (`DASH=150 DASHT=30` for the long dash). Copter 4.7 names: `ATC_ANGLE_MAX` (deg), `WP_SPD` (m/s).
- **Camera:** `sudo apt install gstreamer1.0-plugins-ugly gstreamer1.0-libav gstreamer1.0-tools gstreamer1.0-plugins-bad`,
  run `iris_runway.sdf`, turn the stream on with
  `gz topic -t /world/iris_runway/model/iris_with_gimbal/model/gimbal/link/pitch_link/sensor/camera/image/enable_streaming -m gz.msgs.Boolean -p "data: 1"`,
  view it with
  `gst-launch-1.0 udpsrc port=5600 caps="application/x-rtp,media=video,clock-rate=90000,encoding-name=H264" ! rtph264depay ! h264parse ! avdec_h264 ! videoconvert ! autovideosink`.
  For the gimbal, add `ardupilot_gazebo/config/gazebo-iris-gimbal.parm` to SITL's `--defaults` (see `test/fly_gimbal.py`).
- **Map:** `scripts/get_map_from_github.sh`, then pick map type "Custom" in Mission Planner and start SITL with
  `--home 37.87319,-122.25939,90,0`. Swap in any GeoTIFF with `tools/geotiff_to_mp_tiles.py`.

Map image: NAIP aerial photo (USDA, public domain) via github.com/opengeos/data (MIT).
