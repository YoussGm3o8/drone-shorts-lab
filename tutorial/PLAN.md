# Plan: full-length Gazebo + ArduPilot SITL tutorial (YoussGm)

Asked for in a Shorts comment: "it says you're using gazebo can you make a tutorial on how you did this".
Follow-up from the commenter: run it smoothly, connect it to ArduPilot, add a camera, and visual flights showing how the drone reacts to different values.

Format: about 13 min, 16:9, real screen recordings only, captions and command callouts, gaps for Youssef's voiceover. What the voice says must match the screen.

Draft chapters (to be re-centered on the commenter's ask):
- 0:00 Cold open (tiltrotor transition, hexa)
- 0:30 How the pieces fit: Gazebo, ArduPilot SITL, plugin, Mission Planner
- Install Gazebo Harmonic (normal route is apt; built from source on screen, sped up)
- Build ArduPilot SITL
- Build the ardupilot_gazebo plugin and set the env vars
- First flight
- Camera (new, from the commenter)
- Change parameters and watch the difference (new, from the commenter)
- Custom airframe: hexa X
- Mission Planner on Linux (Mono), connect and fly a mission
- Break it: motor cut
- Bonus: Claude designs a tiltrotor, then fly it from Mission Planner
- Outro
