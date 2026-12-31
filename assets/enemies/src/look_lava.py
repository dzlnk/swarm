"""python look_lava.py module out.png  yaw,pitch,zoom,cx,cy,cz ...   (views of the last build)"""
import sys, importlib, kit
from PIL import Image; import numpy as np
mod = importlib.import_module(sys.argv[1]); m = mod.m; kit.load(m); ims = []
bg = (.16, .13, .15)
for a in sys.argv[3:]:
    v = [x for x in a.split(',')]; yaw, pit, z, cx, cy, cz = map(float, v[:6]); pose = m.pose(v[6], float(v[7])) if len(v) > 6 else (m.pose('idle', 0) if 'idle' in m.clips else None)
    ims.append(kit.shot(m, pose, yaw, pitch=pit, zoom=z, center=(cx, cy, cz), size=(480, 560), bg=bg))
Image.fromarray(np.hstack(ims)).save(sys.argv[2])
