# Bird strike: sparrow, pigeon, goose

Short: "A Canada goose hits a hovering drone at 50 km/h"

```
python fly.py bird sparrow
python fly.py bird pigeon
python fly.py bird goose
```

Run from `round7/`. The flight code is the `bird()` function in [`fly.py`](../../fly.py), and the video is [`video/s_bird.py`](../../video/s_bird.py).

- The drone hovers at 10 m in GUIDED.
- The bird is a ball with the mass and size of each bird (sparrow 30 g, pigeon 450 g, goose 3.5 kg). The Director plugin holds it on a hidden perch, then drives it at 14 m/s (50 km/h) toward the drone until 0.35 m short, and lets it fly free into the frame.
- The bird mesh in the video (`lib/birdvis.py`) is drawn over the ball's recorded pose. The collision is the ball.

Result in the video: Sparrow: the drone moves 32 cm and tilts 7°. Pigeon: shoved 1.4 m, tilted 39°. Goose: thrown 19 m, tilted 50°, and the drone flies itself back to its spot about 6 s later.
