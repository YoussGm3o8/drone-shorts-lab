"""runs/sheep/flock.json -> data/sheep_flock.json: one flat list each for position, heading and speed, 10 Hz, 40 sheep"""
import json; from pathlib import Path
R = Path(__file__).resolve().parents[1]; d = json.load(open(R / 'runs/sheep/flock.json')); fl = lambda k: [x for r in d[k] for x in r]
json.dump(dict(t0=d['t'][0], dt=.1, p=fl('p'), h=fl('h'), s=fl('s')), open(R / 'data/sheep_flock.json', 'w'), separators=(',', ':'))
