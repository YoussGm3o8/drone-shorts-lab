# Voiceover script: "Simulate drones for free (Gazebo + ArduPilot + Mission Planner)"

Timed to `tutorial_no_voice.mp4` (18:29). Each block is one shot. Read the line while that shot is on screen; the time range is how long you have. About 2.5 words a second fits comfortably. Lines marked (optional) can be skipped if you'd rather let the screen play.

On-screen captions already carry the commands, so the voice is there to say *why*, not to read the terminal.

---

## Preview

**0:00–0:10** · tiltrotor transitioning over the runway
> This is a tiltrotor I simulated for free. It takes off like a drone, tilts its motors and flies like a plane, all running real ArduPilot code.

**0:10–0:17** · quad dashing forward with a hard lean
> And this is what happens when you change one number in the flight controller.

**0:17–0:25** · live gimbal camera window
> You can stream a camera from the sim,

**0:25–0:33** · Mission Planner flying the square
> and fly the whole thing from Mission Planner, on Linux.

**0:33–0:39** · title card
> A lot of you asked how I set this up, so here's the whole thing from zero. Every command is in the description.

## 1. Install Gazebo

**0:39–0:42** · chapter card
> First, Gazebo.

**0:42–0:49** · git clone drone-shorts-lab
> I put every script from this video in one repo. Clone it first.

**0:49–0:57** · head of build_gazebo_harmonic.sh
> This script builds Gazebo Harmonic from source. On Ubuntu you can also install it with apt, which is faster.

**0:57–1:05** · build running
> The source build takes a while, so I cut it.

**1:05–1:13** · gz sim --versions
> When it's done, gz sim version 8 means you've got Harmonic, which is what the ArduPilot plugin uses here.

## 2. Build ArduPilot SITL

**1:13–1:16** · chapter card
> Next, ArduPilot SITL.

**1:16–1:28** · git clone ardupilot
> SITL means software in the loop. It's the exact same flight code that runs on a real flight controller, just compiled for your PC.

**1:28–1:43** · install-prereqs-ubuntu.sh
> ArduPilot ships a script that installs everything you need to build it. Run it once and reload your profile.

**1:43–1:53** · waf configure --board sitl
> Configure for the SITL board,

**1:53–2:03** · ./waf copter, ls build/sitl/bin
> then build copter. That arducopter file is your simulated flight controller.

**2:03–2:16** · ./waf plane
> I'm building plane too, because we'll fly a tiltrotor at the end.

## 3. The ardupilot_gazebo plugin

**2:16–2:19** · chapter card
> Now the part that connects them.

**2:19–2:38** · apt install dependencies
> Gazebo does the physics and the 3D world. ArduPilot does the flying. The ardupilot_gazebo plugin passes sensor data one way and motor commands the other. These packages are what it needs, and GStreamer is for the camera later.

**2:38–2:49** · clone ardupilot_gazebo
> Clone the plugin,

**2:49–3:04** · GZ_VERSION=harmonic, cmake, make
> set GZ_VERSION to harmonic so it builds against the right Gazebo, then cmake and make.

**3:04–3:07** · ls *.so
> There's the plugin.

**3:07–3:29** · two export lines into .bashrc
> These two lines tell Gazebo where to find the plugin and the drone models. Skip this and Gazebo opens, but the drone won't connect. That's the number one reason people get stuck.

## 4. First flight

**3:29–3:32** · chapter card
> Let's fly.

**3:32–3:39** · gz sim -r iris_runway.sdf (4x)
> Start Gazebo with the iris runway world. Dash r means start the physics right away.

**3:39–3:51** · right-click, Follow
> Right-click the drone and pick Follow so the camera stays on it.

**3:51–4:00** · sim_vehicle.py --model JSON
> In a second terminal, sim_vehicle starts ArduCopter. Model JSON is the important bit: it tells SITL to use Gazebo for physics instead of its own.

**4:00–4:08** · waiting for GPS (8x)
> Then wait for the simulated GPS to lock.

**4:08–4:22** · mode guided, arm throttle, takeoff 10
> Guided mode, arm, take off to ten meters. Same commands you'd send a real drone.

**4:22–4:35** · hover (3x)
> And it's flying. Gazebo is doing the physics, ArduPilot is doing the control.

**4:35–4:46** · mode land (4x)
> Land, and it disarms on its own.

## 5. Running it smoothly

**4:46–4:49** · chapter card
> The most common complaint: it's slow or choppy.

**4:49–4:56** · Gazebo opening (4x)
> Here's how to check.

**4:56–5:13** · pointer on the real-time factor
> Bottom right is the real-time factor. A hundred percent means the sim runs at real speed. ArduPilot waits for Gazebo, so if this number is low, everything feels slow.

**5:13–5:22** · gz topic stats: about 12%
> With the 3D view open on this machine, I'm getting around twelve percent. This one has no graphics card, so drawing the world is the bottleneck.

**5:22–5:34** · Ctrl+C, gz sim -s (2x)
> Fix: run Gazebo headless with dash s. No window, just physics.

**5:34–5:50** · stats again: about 50%
> About fifty percent now, four times faster. On a PC with a decent GPU you'll get a lot closer to real time even with the window open. And close other heavy apps while you sim.

## 6. Mission Planner on Linux

**5:50–5:53** · chapter card
> Typing commands works, but most people fly with a ground station.

**5:53–6:23** · apt install dotnet and mono
> Mission Planner is usually a Windows thing, but it runs on Linux with Mono. Install .NET and Mono first.

**6:23–6:36** · git clone MissionPlanner
> Then clone Mission Planner from GitHub,

**6:36–6:50** · ./Linux/build.sh
> and build it with the Linux script that comes in the repo.

**6:50–6:57** · Gazebo starting (6x)
> Start Gazebo like before.

**6:57–7:06** · sim_vehicle --custom-location
> This time I give SITL a start location. My map is a free aerial photo of a field at UC Berkeley, which I pulled from GitHub with a script in my repo, so the drone starts right on it.

**7:06–7:13** · waiting for GPS (8x)
> GPS lock,

**7:13–7:28** · mono MissionPlanner.exe
> then launch Mission Planner with mono.

**7:28–7:51** · Connect: UDP, CONNECT, port OK
> Pick UDP, hit connect, and keep the default port. SITL is already sending to it, so it connects right away.

**7:51–8:09** · PLAN tab, Takeoff to 20 m
> Plan tab. Set the default altitude, then right-click the map and add a takeoff to twenty meters.

**8:09–8:22** · four waypoint clicks, Write
> Click four times for four waypoints, and Write sends the mission to the drone.

**8:22–8:39** · DATA, Actions, Mission_Start, Arm, Do Action
> Back on the data tab, under Actions, pick Mission Start. Arm, then hit Do Action quickly, or the drone disarms itself for sitting idle.

**8:39–8:59** · takeoff (2x)
> It takes off and heads to the first waypoint,

**8:59–9:29** · flying the square (8x)
> and flies the square on its own. You can watch it on the map and in Gazebo at the same time.

**9:29–9:40** · RTL clicked
> At the last waypoint I switch to RTL, return to launch.

**9:40–10:01** · return and land (6x)
> It flies home and lands where it took off.

## 7. Adding a camera

**10:01–10:04** · chapter card
> Next, a camera.

**10:04–10:09** · Gazebo (8x)
> This drone model already has a gimbal with a camera on it.

**10:09–10:19** · sim_vehicle --add-param-file gimbal parm
> Add the gimbal param file that comes with the plugin, so ArduPilot knows how to aim it.

**10:19–10:27** · waiting for GPS (10x)
> (optional) Wait for GPS again.

**10:27–10:34** · enable_streaming topic
> This one command tells Gazebo to start streaming the camera.

**10:34–10:51** · gst-launch, video window appears
> And this GStreamer command plays it on port fifty-six hundred. That's the drone's view, live.

**10:51–11:06** · rc 6, rc 8, guided, arm, takeoff
> Center the gimbal roll and yaw so the picture's straight, then take off.

**11:06–11:14** · climbing (3x)
> (optional) Climbing.

**11:14–11:28** · rc 7 1700
> Channel seven tilts the camera. Seventeen hundred is level, looking at the horizon.

**11:28–11:46** · fly 40 m forward
> Fly forward and you can see the runway move under you.

**11:46–11:59** · rc 7 1300
> Thirteen hundred points it straight down, which is what you'd use for mapping.

**11:59–12:10** · rc 7 1500
> And fifteen hundred is in between, forty-five degrees.

**12:10–12:20** · land (6x)
> (optional) Land.

## 8. Change a value, watch it fly

**12:20–12:23** · chapter card
> Now the fun part. Change a value and see what it does.

**12:23–12:28** · Gazebo (6x)
> Same setup.

**12:28–12:45** · cat chase_cam.sh, run it
> I made a small script that makes Gazebo's camera chase the drone and keep looking at it, so you can see how it moves. It's in the repo.

**12:45–12:54** · start SITL
> Start SITL,

**12:54–13:01** · GPS (10x)
> (optional) wait for GPS,

**13:01–13:12** · guided, arm, takeoff
> take off,

**13:12–13:19** · climbing (3x)
> (optional) and climb.

**13:19–13:40** · position 60 0 0 at WP_SPD 10
> First, speed. WP_SPD is how fast it flies to a target, ten meters a second by default. I'm sending it sixty meters forward.

**13:40–13:45** · param set WP_SPD 3
> Now set it to three,

**13:45–14:00** · same dash at 3 m/s (3x)
> and the same move is slow and gentle. Even at three times speed, it crawls.

**14:00–14:07** · WP_SPD 10, WP_ACC 8
> Back to ten. Now WP_ACC, how hard it's allowed to accelerate. From two and a half to eight.

**14:07–14:26** · hard lean on the dash
> Look at the lean. A multirotor speeds up by tilting, so more acceleration means it pitches way over at the start and the stop.

**14:26–14:30** · ATC_ANGLE_MAX 10
> Now cap the lean angle to ten degrees.

**14:30–14:46** · capped dash (1.5x)
> Same command, but it stays almost flat. It can't lean, so it can't speed up as fast.

**14:46–14:51** · reset, rate P to 0.45
> Put those back. Last one: the rate P gains, the controller's stiffness, from point one three five to point four five.

**14:51–15:12** · shaking
> Way too much. It overcorrects every little error and starts shaking. ArduPilot even warns about thrust loss. This is what a badly tuned drone looks like, and here it costs you nothing.

**15:12–15:21** · back to 0.135 (2x)
> Back to default and it settles right down.

**15:21–15:28** · land (6x)
> (optional) Land.

## Bonus: tiltrotor VTOL

**15:28–15:31** · chapter card
> Bonus round.

**15:31–15:41** · head of make_tiltrotor.py
> I asked Claude to design a tiltrotor for Gazebo. What came out is a Python script that writes the whole model: body, wings, tilting motors and the plugin setup.

**15:41–15:48** · run it, ls models/tiltrotor
> Run it and you get a Gazebo model folder.

**15:48–15:51** · export GZ_SIM_RESOURCE_PATH
> Add it to Gazebo's path,

**15:51–15:59** · Gazebo opens (4x)
> and open the world.

**15:59–16:08** · sim_vehicle -v ArduPlane -f quadplane
> This time it's ArduPlane in quadplane mode, plus a param file that sets up the tilt and the V-tail.

**16:08–16:14** · GPS (6x)
> (optional) GPS lock.

**16:14–16:24** · chase cam on the tiltrotor
> Point the chase camera at it,

**16:24–16:31** · wp load mission file
> load a mission from a file instead of clicking it,

**16:31–16:39** · mode auto, arm throttle
> auto mode, arm.

**16:39–16:51** · VTOL takeoff
> It takes off straight up like a quad,

**16:51–17:10** · transition
> then the front motors tilt forward. Once it has enough airspeed, the wing carries the weight and it's flying as a plane.

**17:10–17:37** · square as a plane (4x)
> Four hundred meter square, banking through the turns. Same ArduPilot code that flies real VTOLs.

**17:37–17:57** · back to hover (2x)
> At the end it slows down, switches back to hover,

**17:57–18:20** · landing (4x)
> and lands vertically on the runway.

## Outro

**18:20–18:29** · "Your turn" card
> That's everything. All the scripts, the models and even these screen recordings are on my GitHub, link below. Change the values, break it, and tell me what I should simulate next.
