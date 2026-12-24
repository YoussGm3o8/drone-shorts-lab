"""render only the music of a short, to check it: python tools/mus.py <short> dur id=t id=t ... -> out/<short>_mus.wav, prints levels per second"""
import sys, os, importlib.util
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'lib10'), str(R.parent / 'round8/lib')]; os.environ.setdefault('SF2', '/usr/share/sounds/sf3/MuseScore_General_Full.sf3')
import numpy as np, soundfile as sf
n = sys.argv[1]; dur = float(sys.argv[2]); c = {a.split('=')[0]: float(a.split('=')[1]) for a in sys.argv[3:]}
s = importlib.util.spec_from_file_location('song', R / 'music' / f'{n}.py'); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); x = np.asarray(m.song(dur, c)); sf.write(R / f'out/{n}_mus.wav', x / np.abs(x).max() * .8, 48000)
k = 48000; print(n, len(x) / k, ' '.join(f'{20 * np.log10(np.sqrt(np.mean(x[i * k:(i + 1) * k] ** 2)) + 1e-6):.0f}' for i in range(int(dur))))
