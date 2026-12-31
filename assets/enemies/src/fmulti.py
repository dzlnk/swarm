"""python fmulti.py yeti out 'clip:yaw:t0:t1:n' ...: one row per clip -> /tmp/<out>.png"""
import sys, importlib, numpy as np
from kit import *
from PIL import Image
if __name__ == '__main__':
    M = importlib.import_module(sys.argv[1]).m; load(M); rows = []
    for a in sys.argv[3:]:
        c, y, a0, a1, n = a.split(':'); rows.append(np.hstack([shot(M, M.pose(c, t), float(y), size=(1600 // int(n), 210), pitch=2, ss=1, zoom=.8) for t in np.linspace(float(a0), float(a1), int(n))])[:, :1590])
        rows[-1] = np.pad(rows[-1], ((0, 0), (0, 1590 - rows[-1].shape[1]), (0, 0)))
    Image.fromarray(np.vstack(rows)).save('/tmp/%s.png' % sys.argv[2])
