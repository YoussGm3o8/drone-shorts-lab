"""frames + music + effects -> mp4.   python tools/finish.py <short> <frames_dir> <meta.json> <out.mp4>
music/<short>.py has song(dur, cues) -> stereo array at 48 kHz. meta.sfx is a list of {t, n, v, pan, ...}, meta.hum a list of [t, pitch, volume] for the motors."""
import sys, json, subprocess, importlib.util, os
from pathlib import Path
R = Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R / 'lib10')]
os.environ.setdefault('SF2', '/usr/share/sounds/sf3/MuseScore_General_Full.sf3')
import numpy as np, soundfile as sf
from sfx import sfx, SR, filt
name, frames, meta, out = sys.argv[1], *map(Path, sys.argv[2:5]); m = json.load(open(meta)); dur = m['dur']; n = int(dur * SR)
s = importlib.util.spec_from_file_location('song', R / 'music' / f'{name}.py'); song = importlib.util.module_from_spec(s); s.loader.exec_module(song)
mus = np.asarray(song.song(dur, m['cues'])); mus = mus[:n] if len(mus) >= n else np.pad(mus, ((0, n - len(mus)), (0, 0))); mus = mus / np.sqrt(np.mean(mus ** 2)) * .11
fx = np.zeros((n, 2)); duck = np.ones(n)
for e in m['sfx']:
    e = dict(e); t, nm, v, pan, dk = e.pop('t'), e.pop('n'), e.pop('v', .5), e.pop('pan', 0), e.pop('duck', 0); x = sfx(nm, **e) * v * .5; x = x * [1 - max(0, pan), 1 + min(0, pan)]; i = int(t * SR)
    if i < 0: x = x[-i:]; i = 0
    k = min(len(x), n - i)
    if k > 0: fx[i:i + k] += x[:k]
    if dk and k > 0: a = min(n, i + int(dk * SR)); duck[i:a] = .35
duck = filt(duck - 1, 6) + 1
if m.get('hum'):
    h = np.array(m['hum']); t = np.arange(n) / SR; f = np.interp(t, h[:, 0], h[:, 1]); v = np.interp(t, h[:, 0], h[:, 2]); ph = np.cumsum(f) / SR; z = sum((2 * ((ph * k + j) % 1) - 1) * a for k, j, a in ((1, 0, 1), (1.013, .3, .8), (.989, .6, .8), (2.01, .1, .4))); z = filt(filt(z, 1700), 110, 'high') * v * .05; fx += np.stack([z, np.roll(z, 30)], 1)
mix = mus * duck[:, None] + fx; pk = np.abs(mix).max(); mix = np.tanh(mix / max(1, pk) * 1.1) / np.tanh(1.1); w = out.with_suffix('.wav'); sf.write(w, mix * .9, SR)
an = subprocess.run(['ffmpeg', '-hide_banner', '-i', w, '-af', 'loudnorm=I=-13:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr; j = json.loads(an[an.rindex('{'):an.rindex('}') + 1])
af = f"loudnorm=I=-13:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true,aresample=48000,alimiter=limit=0.72:attack=2:release=60:level=false"
subprocess.run(['ffmpeg', '-y', '-hide_banner', '-loglevel', 'error', '-framerate', str(m['fps']), '-i', str(frames / '%05d.jpg'), '-i', w, '-af', af, '-ar', '48000', '-c:v', 'libx264', '-preset', 'medium', '-crf', '17', '-pix_fmt', 'yuv420p', '-color_range', 'tv', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=in_range=full:out_range=tv:out_color_matrix=bt709', '-maxrate', '16M', '-bufsize', '24M', '-c:a', 'aac', '-aac_ms', '0', '-aac_is', '0', '-aac_pns', '0', '-aac_tns', '0', '-b:a', '256k', '-shortest', '-movflags', '+faststart', str(out)], check=True)
w.unlink(); print(out, f'{dur:.1f}s', 'music LUFS', j['input_i'], out.stat().st_size // 1000, 'kB')
