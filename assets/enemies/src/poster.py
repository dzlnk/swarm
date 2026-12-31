"""Line-ups of finished enemies -> preview/zombie.png and preview/bossowie.png"""
import json, os, pickle, sys
from PIL import Image, ImageDraw
from kit import *
A = [('City', 'Walker Runner Brute Spitter', 'Butcher Mutant Plague Titan'), ('Frost', 'Frozen SnowRunner FrostBrute IceSpitter', 'Yeti Wendigo IceWitch IceKing'), ('Inferno', 'Burned Imp MagmaBrute Bomber', 'Hellhound Reaper LavaGolem Overlord')]
BG = dict(City=(.80, .66, .50), Frost=(.55, .72, .88), Inferno=(.32, .20, .24))
def stub(key):
    m = Monster(key, json.load(open('%s/%s/rig.json' % (OUT, key)))['height'], {}); r = json.load(open('%s/%s/rig.json' % (OUT, key))); m.built = pickle.load(open('%s/%s/build.pkl' % (OUT, key), 'rb'))
    for s in r['segs']: m.segs[s['name']] = Seg(s['name'], s['parent'], s['pivot'], 0, 0, s['glow'], s['atlas'])
    for n, c in r['clips'].items(): m.clips[n] = dict(dur=c['dur'], loop=c['loop'], events=c['events'], keys=[(t, e, {b: v}) for b, ks in c['tracks'].items() for t, e, v in ks])
    return m
if __name__ == '__main__':
    for i, name, clip, w, h in ((1, 'zombie', 'walk', 420, 460), (2, 'bossowie', 'roar', 560, 620)):
        rows = []
        for a in A:
            row = []
            for k in a[i].split():
                m = stub(k); t = m.clips[clip]['events'].get('roar', .1) + (.25 if i == 2 else 0); row.append(shot(m, m.pose(clip, t), yaw=28, pitch=4, size=(w, h), bg=BG[a[0]], zoom=1.0 if i == 1 else .78))
            rows.append(np.hstack(row))
        Image.fromarray(np.vstack(rows)).save('%s/%s.png' % (PREV, name))
