"""python fstrip.py yeti clip yaw t0 t1 n [cols] [dict]: grid of frames for close checks of a clip -> /tmp/<clip>.png"""
import sys, importlib, numpy as np
from kit import *
from PIL import Image
if __name__ == '__main__':
    M = importlib.import_module(sys.argv[1]).m; load(M); c, yaw, a, b, n = sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]); col = int(sys.argv[7]) if len(sys.argv) > 7 else 6
    k = dict(size=(270, 270), pitch=4, ss=1, zoom=.8); k.update(eval(sys.argv[8]) if len(sys.argv) > 8 else {}); fr = [shot(M, M.pose(c, t), yaw, **k) for t in np.linspace(a, b, n)]
    while len(fr) % col: fr.append(fr[-1] * 0)
    Image.fromarray(np.vstack([np.hstack(fr[i:i + col]) for i in range(0, len(fr), col)])).save('/tmp/%s.png' % c); print([round(float(t), 2) for t in np.linspace(a, b, n)])
