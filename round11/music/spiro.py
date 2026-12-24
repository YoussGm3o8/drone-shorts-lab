"""A little wind-up waltz for a drone that goes round in circles: music box and pizzicato while it flies the plain circle, then the switch brings in a second, faster circle of notes (flute and harp running three times as fast over the same tune)."""
from music import *
def song(dur, c):
    # bars of three: one "bar" of fit() is four beats, so the tempo is set from beats and bars are counted here
    s = Song.fit(c['flip'] + 1.5, 6, 164, key='D', minor=False); b = s.beat_at; D = s.drop_bar * 4; N = int(np.ceil(b(dur) / 3)) + 1; k0 = D // 3; E = int(round(b(c['end']) / 3)); H = int(round(b(c['how']) / 3)); LP = int(round(b(c['laps']) / 3))
    mb = s.part('musicbox', 10, 104, 70, 62); pz = s.part('pizz', 45, 112, 44, 40); bs = s.part('bass', 32, 112, 64, 14); fl = s.part('flute', 73, 92, 84, 56); hp = s.part('harp', 46, 96, 36, 56); st = s.part('strings', 48, 84, 64, 66); ob = s.part('oboe', 68, 84, 52, 50); gl = s.part('glock', 9, 74, 96, 60); dr = s.drums(KIT_BRUSH, 96, 24)
    P = [0, 0, 3, 3, 4, 4, 0, 0, 5, 5, 1, 1, 4, 4, 0, 4]
    TU = [[(0, 2, 4), (2, 1, 5)], [(0, 1, 4), (1, 1, 2), (2, 1, 0)], [(0, 2, 5), (2, 1, 7)], [(0, 2.6, 5)], [(0, 2, 6), (2, 1, 8)], [(0, 1, 6), (1, 1, 4), (2, 1, 1)], [(0, 2, 7), (2, 1, 4)], [(0, 2.6, 2)], [(0, 2, 7), (2, 1, 9)], [(0, 1, 7), (1, 1, 5), (2, 1, 2)], [(0, 2, 8), (2, 1, 5)], [(0, 2.6, 3)], [(0, 1, 6), (1, 1, 8), (2, 1, 11)], [(0, 1, 10), (1, 1, 8), (2, 1, 6)], [(0, 2.6, 7)], [(0, 1, 4), (1, 1, 5), (2, 1, 6)]]
    sh = D % 3   # beats left over so that the drop is a downbeat
    for k in range(-1, N):
        q = k * 3 + sh; r = P[k % 16]; v = s.voice(r, 62); on = q >= D
        if q < 0: continue
        bs.n(q, .9, s.deg(r if k % 2 == 0 else r + 4, -2), 104); [pz.chord(q + i, .35, v[:3], 82 if on else 74) for i in (1, 2)]
        for x, l, n in TU[k % 16]:
            mb.n(q + x, l, s.deg(n, 1), 96)
            if on: ob.n(q + x, l * .95, s.deg(n, 0), 84); 
            if k >= LP: st.n(q + x, l, s.deg(n, 1), 82); st.n(q + x, l, s.deg(n - 2, 1), 66)
        dr.n(q, .2, KICK, 70 if on else 48); [dr.n(q + i, .2, HHC, 56) for i in (1, 2)]
        if on:
            C = [0, 2, 4, 7, 4, 2]   # the small circle: up and round again, twice a bar, three notes to a beat
            for i in range(9):
                n = r + C[i % 6]; (fl if (k // 2) % 2 == 0 or k >= LP else hp).n(q + i / 3, .32, s.deg(n, 1), 78 + (8 if i % 3 == 0 else 0))
                if k >= LP: hp.n(q + i / 3, .32, s.deg(n, 0), 74)
            st.chord(q, 2.95, s.voice(r, 57), 62); k % 2 == 0 and gl.n(q, 1, s.deg(r + 4, 2), 72); dr.n(q + 1, .2, SNARE, 50); dr.n(q + 2, .2, SNARE, 56)
    for q in (D, H * 3 + sh, LP * 3 + sh): dr.n(q, 1.5, CRASH, 74)
    s.cue(D, 'reverse', beats=2, amp=.16)
    for i in range(12): hp.n(D - 2 + i / 6, .3, s.deg(i, 0), 58 + 3 * i)
    e = E * 3 + sh; gl.n(e, 2, s.deg(7, 2), 80)
    return s.render(dur, fade_out=1.2)
