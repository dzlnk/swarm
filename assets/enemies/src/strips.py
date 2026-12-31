"""python strips.py module clip out.png yaw pitch cy t0 t1 n | or explicit times t=.."""
import sys, importlib, kit
from PIL import Image; import numpy as np
mod = importlib.import_module(sys.argv[1]); m = mod.m; kit.load(m); clip = sys.argv[2]; yaw, pit, cy, zoom = map(float, sys.argv[4:8]); ts = [float(x) for x in sys.argv[8:]]
if len(ts) == 1: n = int(ts[0]); d = m.clips[clip]['dur']; ts = [d * i / (n if m.clips[clip]['loop'] else n - 1) for i in range(n)]
ims = [kit.shot(m, m.pose(clip, t), yaw, pitch=pit, zoom=zoom, center=(0, cy, 0), size=(300, 330), bg=(.16, .13, .15), ss=1) for t in ts]
k = 6; ims += [np.zeros_like(ims[0])] * (-len(ims) % k); Image.fromarray(np.vstack([np.hstack(ims[i:i + k]) for i in range(0, len(ims), k)])).save(sys.argv[3]); print([round(t, 2) for t in ts])
