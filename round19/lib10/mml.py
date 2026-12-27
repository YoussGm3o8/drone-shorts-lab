"""Port of ArduPilot's libraries/AP_Notify/MMLPlayer.cpp: tune string -> [(start s, length s, Hz)]. TUNES are copied from AP_Notify/ToneAlarm.cpp."""
import math
TUNES = dict(startup='MFT240L8O4aO5dcO4aO5dcO4aO5dcL16dcdcdcdc', throw='MBNT90L4O2A#O3DFN0N0N0', lost='MBT200>A#1', battery='MBNT255>A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8A#8', ready='MFT100L4>G#6A#6B#4')
def play(s, dur=None):
    """dur: how long to listen. Tunes that ask for it (MB) repeat, as the buzzer does."""
    i, tempo, L, mode, octv, rep, t, out = 0, 120, 4, 'N', 4, False, 0.0, []; s = s.upper().replace(' ', '')
    def num():
        nonlocal i; r = 0
        while i < len(s) and s[i].isdigit(): r = (r * 10 + int(s[i])) & 255; i += 1
        return r
    def dots():
        nonlocal i; r = 0
        while i < len(s) and s[i] == '.': r += 1; i += 1
        return r
    ext = lambda p, n: p + sum(p * .5 ** (k + 1) for k in range(n))
    while True:
        if dur is not None and t >= dur: break
        if i >= len(s):
            if not (rep and dur): break
            i, tempo, L, mode, octv = 0, 120, 4, 'N', 4; continue
        c = s[i]; i += 1; note = 0
        if c == 'V': num()
        elif c == 'L': L = num()
        elif c == 'O': octv = min(6, num())
        elif c == '<': octv = max(0, octv - 1)
        elif c == '>': octv = min(6, octv + 1)
        elif c == 'M':
            m = s[i]; i += 1
            if m in 'NLS': mode = m
            else: rep = m == 'B'
        elif c in 'RP': t += ext(240 / tempo / max(1, num()), dots())
        elif c == 'T': tempo = num()
        elif c == 'N':
            note, ln = num(), L
            if note == 0: t += ext(240 / tempo / max(1, num()), dots()); continue
        else:
            note = (9, 11, 0, 2, 4, 5, 7)[ord(c) - 65] + octv * 12 + 1
            if i < len(s) and s[i] in '#+': note += 1; i += 1
            elif i < len(s) and s[i] == '-': note -= 1; i += 1
            ln = num() or L
        if note:
            p = 240 / tempo / ln; sil = p * {'N': 1 / 8, 'S': 1 / 4, 'L': 0}[mode]; p = ext(p - sil, dots())
            f = 880 * 2 ** ((note - 46) / 12); out.append((round(t, 4), round(p if dur is None else min(p, dur - t), 4), round(f, 2))); t += p + sil
    return out
def listen(name, dur):
    """dur seconds of a tune, from its first note (some start with a two second rest)."""
    a = play(TUNES[name], 12); t0 = a[0][0]; return [(round(t - t0, 4), round(min(d, dur - t + t0), 4), f) for t, d, f in a if t - t0 < dur - .02]
