"""Thumbnails for round 7: a zoomed raw frame plus two big lines of text."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import thumb as T
C = T.C

def zoom(img, cx, cy, s):
    w, h = 1080 / s, 1920 / s
    x0 = min(max(cx - w / 2, 0), 1080 - w); y0 = min(max(cy - h / 2, 0), 1920 - h)
    return img.crop((int(x0), int(y0), int(x0 + w), int(y0 + h))).resize((1080, 1920), Image.LANCZOS)

# name: (render, frame, cx, cy, zoom, line1, line2, y1, y2, colour2)
SHOTS = {
    'bird':    ('bird_goose', 136, 620, 950, 1.7, 'GOOSE vs', 'DRONE', 430, 590, C.RED),
    'wire':    ('wire', 200, 420, 900, 1.5, '2.4 cm WIRE', 'vs DRONE', 430, 590, C.RED),
    'roof':    ('roof_35', 240, 600, 880, 1.5, 'AUTO-LAND', 'ON 35°?', 430, 590, C.YEL),
    'drop':    ('drop', 150, 770, 960, 2.4, 'DROP 1 KG', 'MID-AIR', 430, 590, C.YEL),
    'heavy':   ('heavy', 294, 555, 560, 2.2, 'TOO HEAVY', 'TO FLY?', 980, 1140, C.YEL),
    'tug':     ('tug', 165, 525, 900, 1.6, 'DRONE', 'TUG OF WAR', 330, 490, C.YEL),
    'baro':    ('baro', 530, 530, 700, 2.4, 'ON THE GROUND', 'THINKS 10 m UP', 330, 490, C.RED),
    'race':    ('race', 60, 660, 720, 1.3, '30° 45° 60°', 'WHICH WINS?', 330, 490, C.YEL),
    'compass': ('compass', 612, 430, 900, 2.4, 'COMPASS', 'BACKWARDS', 430, 590, C.RED),
}

if __name__ == '__main__':
    out = sys.argv[2] if len(sys.argv) > 2 else T.ROOT + '/out'
    for name in sys.argv[1].split(','):
        r, i, cx, cy, s, l1, l2, y1, y2, c2 = SHOTS[name]
        T.make(zoom(T.raw(r, i), cx, cy, s), l1, l2, f'{out}/{name}_thumb.jpg', y1, y2, c2)
        print('ok', name)
