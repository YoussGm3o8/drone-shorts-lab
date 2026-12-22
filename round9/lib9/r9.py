"""Round 9 paths. Puts round8/lib on sys.path so the round 8 render kit (kit, look, music, comp, aplane, ...) is reused.
Renders and comps still land under round8/ (gitignored), meshes for round 9 under round9/assets (gitignored)."""
import sys
from pathlib import Path
R9 = Path(__file__).resolve().parents[1]
R8LIB = R9.parent / 'round8' / 'lib'
if str(R8LIB) not in sys.path: sys.path.insert(0, str(R8LIB))
if str(R9 / 'lib9') not in sys.path: sys.path.insert(0, str(R9 / 'lib9'))
ASSETS = R9 / 'assets'; MESH9 = ASSETS / 'mesh'; RUNS = R9 / 'runs'; OUT = R9 / 'out'
for d in (MESH9, RUNS, OUT): d.mkdir(parents=True, exist_ok=True)
