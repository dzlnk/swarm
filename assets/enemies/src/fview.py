"""Look-dev helper for the frost bosses: python fview.py yeti name 'dict(yaw=20,zoom=2,center=(0,10,-3))' ..."""
import sys, importlib, numpy as np
from kit import *
from PIL import Image
if __name__ == '__main__':
    M = importlib.import_module(sys.argv[1]).m; load(M); im = []
    for a in sys.argv[3:]:
        k = eval(a); c = k.pop('clip', None); t = k.pop('t', 0); k.setdefault('size', (560, 640)); im.append(shot(M, M.pose(c, t) if c else None, **k))
    Image.fromarray(np.hstack(im)).save('/tmp/%s.png' % sys.argv[2])
