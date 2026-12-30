# A chipped propeller turns the video to jelly

One short in five versions, drawn with the [round 21 kit](../round21_kit). A 249 g drone flies with a bit missing from one propeller tip. It hovers fine, but the heavier blade pulls the motor sideways about 150 times a second, and a camera that reads its picture row by row turns that into wobble.

Every flight is a real ArduCopter 4.7.3 SITL run on my own 249 g quad. The three flights use the same settings.

| Propeller | Missing weight | Motor speed in hover | Sideways pull | How still it hovers (14 s) |
|---|---|---|---|---|
| Whole | 0 | 9,019 rpm | 0 | within 2.0 cm |
| 4 mm off one tip | 0.02 g | 9,214 rpm | 112 g | within 1.9 cm |
| 10 mm off one tip | 0.065 g | 9,574 rpm | 363 g | within 2.0 cm |

All three also fly 4 m sideways and back, and land.

## Why

The pull is missing weight x distance from the middle x turning speed squared. At 9,000 rpm the last part is huge, so a chip as light as a grain of rice pulls like 112 g, and a slightly bigger one pulls harder than the whole drone weighs. The pull goes round with the propeller, so over one turn it cancels out and the drone stays put. The camera still gets shaken, and so do the motor bearings.

## What is calculated, not measured

- **Missing weight:** size of the tip x density of the plastic. Nobody weighed a real chip.
- **How far the camera tips:** a third of a degree for the small chip. That is an assumption for a light camera on a soft mount, about 200 times more than a perfectly stiff drone would move. The bigger cut follows from the logged pull. A good gimbal would show a lot less.
- **The bend:** each row of the picture is moved by where the motor stood in the flight log when that row was read. 16 ms from top row to bottom row, 50 pictures a second, played at 30, so the wobble is at 60% speed.

The simulator has no camera, vibration of the arms or bearing wear. For how bad this gets on a real drone: cut tips have been flown for real in [this dataset](https://arxiv.org/abs/2410.05447), and the [common limits for small machines](https://vibromera.eu/glossary/iso-10816-1) call more than 4.5 mm/s of shake bad enough to cause damage. The small chip gives the simulated body 4.6 mm/s, the bigger cut 14.3 mm/s.

## What's in here

- `flights/fly_chip.py` starts SITL and flies the three cases. `flights/lib/chip.py` is the drone with the missing bit. It also needs the files in [round21_kit/pilot/flight/lib](../round21_kit/pilot/flight/lib)
- `data/` the part of the three flight logs used in the video, and `pile.npz` from the [grapes](../grapes) short
- `shorts/jelly.py` the rolling shutter. `shorts/office.py` the office, the cutters and the jelly. `shorts/chip.py` the shots. `shorts/gk.py` the drone and the bear
- `shorts/cut.py` puts the five versions together, `shorts/chip_song.py` is the song, `shorts/sound.py` the sounds of each version, `shorts/pulse.py` checks the beat, `sound/` is what they are made with

## Run it

```
cp -r ../round21_kit ~/chip && cp shorts/*.py ~/chip && cp -r data sound ~/chip && cd ~/chip
bash setup.sh && . ./env.sh
$PY chip.py make
$PY cut.py make A B C D E
$PY sound.py A B C D E
```

About 4 hours on 4 CPU cores.

## What's staged

The bear, the office, the stapler in jelly, and somebody cutting the tip off on purpose. The spinning propeller is shown in extreme slow motion.

Sounds: recordings are CC0 (Kenney, sonic-pi-samples), the rest is made in code.

Simulation only. Don't fly with a damaged propeller, change it.
