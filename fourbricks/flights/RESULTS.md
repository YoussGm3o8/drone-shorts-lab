# The flights, Jan 1, 2027
24 counted flights, 6 per spot, ArduCopter 4.7.3 in simulation, no real drone flown. Rules in RULES.md.

```
== arm0 arm 0 CRASH at 46.33
== arm1 arm 1 CRASH at 46.20
== arm2 arm 2 CRASH at 46.20
== arm3 arm 3 CRASH at 46.04
== arm4 arm 4 CRASH at 46.23
== arm5 arm 5 CRASH at 46.31
== rope0 rope 0 no crash
== rope1 rope 1 no crash
== rope2 rope 2 no crash
== rope3 rope 3 no crash
== rope4 rope 4 no crash
== rope5 rope 5 no crash
== top0 top 0 no crash
== top1 top 1 no crash
== top2 top 2 no crash
== top3 top 3 no crash
== top4 top 4 no crash
== top5 top 5 no crash
== under0 under 0 no crash
== under1 under 1 no crash
== under2 under 2 no crash
== under3 under 3 no crash
== under4 under 4 no crash
== under5 under 5 no crash
```

On the arm: motor 1 (front right, over the brick) goes to full, motor 2 (opposite) drops to its idle, the other two stay in between, and it still tips before it has climbed. It tips about 3 s after the take-off command.
../data/*.npz: P, about 100 rows a second: time, N E down, quaternion, velocity, turn rate, rps of motor 1 to 4 (front right, back left, front left, back right), brick N E down, rope pull N, broken propellers, crash time, contact force.
