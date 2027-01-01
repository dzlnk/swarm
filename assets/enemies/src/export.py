"""out/<Key>/build.pkl + rig.json -> out/<Key>/<Key>.glb and src/client/EnemyClips/<Key>.luau, out/meta.json.

python export.py [Key ...]     without keys: every enemy that has a build
"""
import base64, json, os, pickle, struct, sys
import numpy as np
from kit import OUT, sample, rotm, EASES
CLIPS = os.path.join(OUT, '..', '..', '..', 'src', 'client', 'EnemyClips'); FPS = 30

def glb(key, B, path):
    js = dict(asset=dict(version='2.0', generator='swarm'), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], accessors=[], bufferViews=[], materials=[], textures=[], images=[], samplers=[dict(magFilter=9729, minFilter=9987)])
    blob = bytearray(); mats = {}; info = {}
    def view(b, target=None):
        while len(blob) % 4: blob.append(0)
        js['bufferViews'].append(dict(buffer=0, byteOffset=len(blob), byteLength=len(b), **({'target': target} if target else {}))); blob.extend(b); return len(js['bufferViews']) - 1
    def acc(a, typ, comp, target, mm=False):
        js['accessors'].append(dict(bufferView=view(a.tobytes(), target), componentType=comp, count=len(a) if typ != 'SCALAR' else a.size, type=typ, **(dict(min=a.min(0).tolist(), max=a.max(0).tolist()) if mm else {}))); return len(js['accessors']) - 1
    for page in sorted({m['atlas'] for m in B['meta'].values() if not m['glow']}):
        js['images'].append(dict(mimeType='image/png', name='%s_%d' % (key, page), bufferView=view(open(os.path.join(OUT, key, 'tex%d.png' % page), 'rb').read())))
        js['textures'].append(dict(source=len(js['images']) - 1, sampler=0)); mats[page] = len(js['materials'])
        js['materials'].append(dict(name='%s_%d' % (key, page), pbrMetallicRoughness=dict(baseColorTexture=dict(index=len(js['textures']) - 1), metallicFactor=0, roughnessFactor=1)))
    flip = np.array([-1, 1, -1])  # Roblox turns an imported glTF by 180 degrees about Y, so the file is written already turned
    for n, (v, f) in B['mesh'].items():
        lo, hi = v[np.unique(f)].min(0), v[np.unique(f)].max(0); c = (lo + hi) / 2; uv = B['uv'].get(n); uv = np.zeros((len(f), 3, 2), 'f4') if uv is None else uv
        C = np.concatenate([(v[f] - c).reshape(-1, 3) * flip, B['nrm'][n].reshape(-1, 3) * flip, np.stack([uv[..., 0], 1 - uv[..., 1]], -1).reshape(-1, 2)], 1).astype('f4')
        U, idx = np.unique(np.round(C, 5), axis=0, return_inverse=True); U = np.ascontiguousarray(U.astype('f4')); idx = idx.reshape(-1)
        prim = dict(attributes=dict(POSITION=acc(np.ascontiguousarray(U[:, :3]), 'VEC3', 5126, 34962, True), NORMAL=acc(np.ascontiguousarray(U[:, 3:6]), 'VEC3', 5126, 34962), TEXCOORD_0=acc(np.ascontiguousarray(U[:, 6:]), 'VEC2', 5126, 34962)), indices=acc(idx.astype('u4'), 'SCALAR', 5125, 34963))
        m = B['meta'][n]
        if not m['glow']: prim['material'] = mats[m['atlas']]
        nm = '%s_%s' % (key, n); js['meshes'].append(dict(name=nm, primitives=[prim])); js['nodes'].append(dict(name=nm, mesh=len(js['meshes']) - 1, translation=[float(x) for x in c * flip])); js['scenes'][0]['nodes'].append(len(js['nodes']) - 1)
        info[n] = dict(center=[round(float(x), 4) for x in c], size=[round(float(x), 4) for x in hi - lo], tris=len(f))
    while len(blob) % 4: blob.append(0)
    js['buffers'] = [dict(byteLength=len(blob))]; j = json.dumps({k: v for k, v in js.items() if v != []}).encode(); j += b' ' * (-len(j) % 4)
    open(path, 'wb').write(struct.pack('<III', 0x46546C67, 2, 28 + len(j) + len(blob)) + struct.pack('<II', len(j), 0x4E4F534A) + j + struct.pack('<II', len(blob), 0x004E4942) + blob); return info

def reduce(ts, V, tol):
    """Greedy linear key reduction; V (n,6), error per channel stays below tol."""
    keep = [0]; i = 0; n = len(ts)
    while i < n - 1:
        j = i + 1; best = j; step = 1
        while j < n:
            k = np.arange(i, j + 1); w = ((ts[k] - ts[i]) / (ts[j] - ts[i]))[:, None]
            if (np.abs(V[k] - (V[i] + (V[j] - V[i]) * w)) <= tol).all(): best = j; j += 1
            else: break
        keep.append(best); i = best
    return keep

def clips(key, rig):
    """Key data as base64: per track u8 segment index, u16 count, then keys (u16 frame, 3 x i16 degrees*60, 3 x i16 studs*scale)."""
    names = [s['name'] for s in rig['segs']]; H = rig['height']; ps = 32000 / (H * 14); tol = np.array([.35] * 3 + [H * .0012] * 3); out = []; total = 0
    for cn, c in sorted(rig['clips'].items()):
        nf = max(1, round(c['dur'] * FPS)); fr = np.arange(nf + 1); ts = fr * c['dur'] / nf; b = bytearray()
        for sn, ks in c['tracks'].items():
            ks = [(t, e, np.array(v, float)) for t, e, v in ks]; V = np.array([sample(ks, min(t, c['dur']), c['dur'], c['loop']) for t in ts])
            if np.abs(V).max() < 1e-3: continue
            V[:, :3] = np.unwrap(V[:, :3], axis=0, period=1e9); keep = reduce(ts, V, tol); total += len(keep); b += struct.pack('<BH', names.index(sn), len(keep))
            for i in keep: b += struct.pack('<H6h', i, *[int(np.clip(round(x), -32767, 32767)) for x in (*(V[i, :3] * 40), *(V[i, 3:] * ps))])
        ev = ', '.join('%s = %.3f' % (k, v) for k, v in sorted(c['events'].items(), key=lambda x: x[1]))
        out.append('\t\t%s = { dur = %.3f, frames = %d, loop = %s, events = { %s }, data = "%s" },' % (cn, c['dur'], nf, str(c['loop']).lower(), ev, base64.b64encode(bytes(b)).decode()))
    os.makedirs(CLIPS, exist_ok=True)
    open(os.path.join(CLIPS, key + '.luau'), 'w').write('-- Generated by assets/enemies/src/export.py. Do not edit.\nreturn {\n\tposScale = %.6f,\n\tclips = {\n%s\n\t},\n}\n' % (1 / ps, '\n'.join(out)))
    return total

if __name__ == '__main__':
    mp = os.path.join(OUT, 'meta.json'); meta = json.load(open(mp)) if os.path.exists(mp) else {}
    for key in sys.argv[1:] or sorted(d for d in os.listdir(OUT) if os.path.exists(os.path.join(OUT, d, 'build.pkl'))):
        d = os.path.join(OUT, key); B = pickle.load(open(d + '/build.pkl', 'rb')); rig = json.load(open(d + '/rig.json')); info = glb(key, B, '%s/%s.glb' % (d, key)); k = clips(key, rig)
        meta[key] = dict(height=rig['height'], segs=[{**s, **info[s['name']]} for s in rig['segs']]); print(key, sum(i['tris'] for i in info.values()), 'tris', max(i['tris'] for i in info.values()), 'max', k, 'keys', os.path.getsize('%s/%s.glb' % (d, key)) // 1000, 'KB glb', os.path.getsize(CLIPS + '/' + key + '.luau') // 1000, 'KB clips')
    json.dump(meta, open(mp, 'w'), indent=1)
