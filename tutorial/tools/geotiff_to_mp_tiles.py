# Cut a GeoTIFF into Mission Planner map-cache tiles: <out>/<z>/<y>/<x>.jpg (web mercator, 256 px).
# usage: geotiff_to_mp_tiles.py image.tif outdir zmin zmax
import sys, os, math
import numpy as np, rasterio, mercantile
from rasterio.warp import reproject, transform_bounds, Resampling
from rasterio.transform import from_bounds
from PIL import Image
src_path, out, zmin, zmax = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
src = rasterio.open(src_path)
w, s, e, n = transform_bounds(src.crs, 'EPSG:4326', *src.bounds)
count = 0
for z in range(zmin, zmax + 1):
    for t in mercantile.tiles(w, s, e, n, z):
        b = mercantile.xy_bounds(t)
        dst = np.zeros((3, 256, 256), np.uint8)
        reproject(source=rasterio.band(src, [1, 2, 3]), destination=dst,
                  dst_transform=from_bounds(b.left, b.bottom, b.right, b.top, 256, 256),
                  dst_crs='EPSG:3857', resampling=Resampling.bilinear)
        d = os.path.join(out, str(z), str(t.y)); os.makedirs(d, exist_ok=True)
        Image.fromarray(np.transpose(dst, (1, 2, 0))).save(os.path.join(d, f"{t.x}.jpg"), quality=90)
        count += 1
print(count, "tiles", (w, s, e, n))
