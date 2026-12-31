# ================================================================ clips
LIMBS = {'fR': dict(bones=('LegR', 'ShinR', 'FootR'), pole=(.15, 0, -1), pole0=(0, 0, -1)), 'fL': dict(bones=('LegL', 'ShinL', 'FootL'), pole=(-.15, 0, -1), pole0=(0, 0, -1)),
    'hR': dict(bones=('ArmR', 'ForeR', 'HandR'), pole=(1, .3, .5), pole0=(1, .4, .3), arm=True)}
def lift(rx, fr=3.2, bk=1.2):
    """How far the ankle must rise so that a tilted sole does not cut into the ground."""
    c_, s_ = math.cos(math.radians(rx)), math.sin(math.radians(rx)); return max(0, 1.1 * c_ - 1.1 + max(-fr * s_, bk * s_))
def foot(sx, x, z, yaw, y, rx): return (rx, yaw, 0, x - 1.95 * sx, max(y, lift(rx)) if y > -1 else y, z - .1)
def FR(x=2.3, z=.7, yaw=-16, y=0, rx=0): return foot(1, x, z, yaw, y, rx)
def FL(x=-2.3, z=-.7, yaw=16, y=0, rx=0): return foot(-1, x, z, yaw, y, rx)
def HR(x=8.0, z=-3.2, y=0, rx=0, ry=0, rz=0): return (rx, ry, rz, x - H_[0], y, z - H_[2])           # giant fist: y = 0 rests on the knuckles
CHN = (CX, CY0 - 2.2, CZ); DEATH, CHARGE = 2.8, 2.05
def post(m, fr, loop):
    m.simmed = ('Shackle',)
    r = chain_sim(m, fr, loop, ['Shackle'], CHN, g=75, floor=.3, ref=getattr(m, 'hang', None) if fr[-1][0] not in (DEATH, CHARGE) else None, bodies=(('Chest', (0, 8.6, 0), 2.9), ('Torso', (0, 5.8, .1), 2.5)))
    if not hasattr(m, 'hang'): m.hang = r
def clip(name, dur, keys, loop=False, events=None): bake_clip(m, name, dur, keys, LIMBS, loop, events, post)

I = {'Torso': (-9, -6, -2, .1, -.75, .3), 'Chest': (-15, -5, -4), 'Head': (20, 8, 3), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0), 'ArmL': (26, 0, -6), 'ForeL': (62, 0, 10), 'hR': HR(), 'p:hR': (1, .3, .5), 'w:hR': (1,), 'fR': FR(), 'fL': FL()}
clip('idle', 2.8, [(0, 'spline', I),
    (.7, 'spline', {'Torso': (-8, -6, -1, .15, -.62, .3), 'Chest': (-10, -6, -3), 'Head': (15, 14, 8), 'JawR': (-3, -5, 0), 'JawL': (-3, 5, 0), 'ArmL': (30, 0, -9), 'ForeL': (70, 0, 10)}),
    (1.0, 'spline', {'Head': (15, 15, 10), 'ArmL': (30, 0, -10), 'ForeL': (74, 0, 10)}), (1.12, 'smooth', {'Head': (17, 2, -8), 'ArmL': (40, 0, -14), 'ForeL': (84, 0, 0)}),       # sudden twitch
    (1.5, 'spline', {'Torso': (-10, -5, -3, .05, -.86, .3), 'Chest': (-17, -4, -4), 'Head': (22, -8, -6), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0), 'ArmL': (27, 0, -6), 'ForeL': (66, 0, 10)}),
    (2.2, 'spline', {'Torso': (-8, -6, -2, .1, -.65, .3), 'Chest': (-11, -6, -4), 'Head': (16, 0, 0), 'JawR': (-2, -4, 0), 'JawL': (-2, 4, 0), 'ArmL': (30, 0, -8)}),
    (2.8, 'spline', I)], loop=True)

# --- walk: 10 studs/s on two feet and one fist
CY, V = 1.2, 10.
def track(mk, x, yaw):
    k = [(0, -.262, 11, 0), (.07, -.192, 0, 0), (.42, .158, 0, 0), (.56, .27, -22, .4), (.68, .25, -42, 1.3), (.86, -.10, -8, 1.3), (1.0, -.26, 16, .7), (1.13, -.31, 13, .12)]
    return [(t, 'linear' if .05 < t < .5 else 'spline', mk(x, z * V, yaw, y, r)) for t, z, r, y in k] + [(CY, 'spline', mk(x, -.262 * V, yaw, 0, 11))]
def shifted(tr, d):
    """The same loop, d seconds later."""
    A = [(t, e, np.array(v, float)) for t, e, v in tr]; o = sorted([((t + d) % CY, e, v) for t, e, v in tr[:-1]]); z = tuple(sample(A, (CY - d) % CY, CY, True))
    return [(0., 'spline', z)] + [q for q in o if .001 < q[0] < CY - .001] + [(CY, 'spline', z)]
hand = [(0, 'spline', HR(7.6, -5.2, 0, 8)), (.05, 'linear', HR(7.6, -4.7, 0, 0)), (.44, 'linear', HR(7.6, -.8, 0, 0)), (.56, 'spline', HR(7.9, .7, .7, -26)), (.78, 'spline', HR(8.6, -1.0, 2.2, -10)), (1.0, 'spline', HR(8.2, -4.9, 1.9, 26)), (1.12, 'spline', HR(7.7, -5.7, .7, 18)), (CY, 'in', HR(7.6, -5.2, 0, 8))]
wk = [(t, e, {'fR': v}) for t, e, v in track(FR, 1.8, -9)] + [(t, e, {'fL': v}) for t, e, v in shifted(track(FL, -1.8, 9), .6)] + [(t, e, {'hR': v}) for t, e, v in shifted(hand, .64)]
A0 = {**{k: v for k, v in I.items() if k not in ('fR', 'fL', 'hR')}, 'Torso': (-11, 12, 3, -.2, -.75, .1), 'Chest': (-15, -14, 4), 'Head': (22, 3, -6), 'ArmL': (52, 0, -8), 'ForeL': (58, 0, 10)}
clip('walk', CY, wk + [(0, 'spline', A0),
    (.12, 'spline', {'Torso': (-12, 10, 0, .2, -1.0, .1), 'Chest': (-19, -14, 4), 'Head': (27, 4, -2)}),
    (.34, 'spline', {'Torso': (-9, -1, -3, .5, -.5, .1), 'Chest': (-11, -4, 4), 'Head': (17, 2, 4), 'JawR': (-6, -8, 0), 'JawL': (-6, 8, 0)}),
    (.62, 'spline', {'Torso': (-12, -12, -3, .35, -.7, .1), 'Chest': (-18, 6, -4), 'Head': (24, 4, 8), 'ArmL': (8, 0, -12), 'ForeL': (78, 0, 10), 'JawR': (0, 0, 0), 'JawL': (0, 0, 0)}),
    (.76, 'spline', {'Torso': (-14, -11, -4, .15, -1.0, .1), 'Chest': (-22, 7, -7), 'Head': (31, 2, 8), 'ArmL': (2, 0, -14)}),
    (.98, 'spline', {'Torso': (-10, 1, 3, -.4, -.5, .1), 'Chest': (-14, -4, -1), 'Head': (20, 2, -1), 'ArmL': (30, 0, -10), 'JawR': (-6, -8, 0), 'JawL': (-6, 8, 0)}), (CY, 'spline', A0)], loop=True, events={'step': .04, 'step2': .64})

OPEN = {'JawR': (-30, -30, 0), 'JawL': (-30, 30, 0)}; SHUT = {'JawR': (0, 0, 0), 'JawL': (0, 0, 0)}
clip('attack', .9, [(0, 'spline', I),
    (.3, 'out', {'Torso': (-2, -24, -5, .5, -.8, .5), 'Chest': (2, -26, -8), 'Head': (4, 40, 4), 'ArmL': (50, 0, -20), 'hR': HR(11.6, 2.4, 4.2, 10, -70, 40), 'p:hR': (.3, .6, 1)}),
    (.38, 'linear', {'Torso': (-1, -26, -5, .5, -.8, .55), 'Chest': (3, -28, -8), 'hR': HR(11.6, 2.8, 4.4, 10, -76, 42)}), (.45, 'linear', {'hR': HR(11.4, -4.2, 3.0, 40, -30, 20)}),
    (.51, 'in', {'Torso': (-14, 16, 3, -.4, -1.1, -.9), 'Chest': (-20, 26, 2), 'Head': (22, -26, 0), **OPEN, 'ArmL': (-20, 0, -30), 'hR': HR(4.4, -9.6, 1.8, 62, 12, 0), 'p:hR': (1, .5, .2), 'fR': FR(rx=-10)}),
    (.62, 'out', {'Torso': (-13, 22, 4, -.6, -1.1, -.8), 'Chest': (-17, 36, 4), 'Head': (18, -42, 0), 'hR': HR(-1.4, -8.4, 2.6, 60, 50, 0), 'fR': FR(rx=-10)}), (.9, 'smooth', I)], events={'whoosh': .4, 'hit': .49})
clip('hit', .35, [(0, 'spline', I), (.08, 'out', {'Torso': (-2, -8, 1, .2, -.85, .6), 'Chest': (0, -12, 2), 'Head': (30, 20, 12), 'JawR': (-16, -18, 0), 'JawL': (-16, 18, 0), 'ArmL': (44, 0, -34)}), (.35, 'smooth', I)])
clip('spawn', .9, [(0, 'hold', {**I, 'Torso': (-9, -6, -2, .1, -19.5, .3), 'hR': HR(8, -2, -12, 160), 'fR': FR(y=-19), 'fL': FL(y=-19)}), (.3, 'out', {'hR': HR(8.6, -2.6, 3.5, 150)}), (.45, 'in', {'hR': HR()}),
    (.66, 'out', {'Torso': (2, -6, 0, .1, .3, .3), 'Chest': (4, 0, 0), 'Head': (20, 0, 0), **OPEN, 'fR': FR(y=.4, rx=-10), 'fL': FL(y=.4, rx=-10), 'hR': HR()}), (.78, 'in', {'Torso': (-11, -6, -2, .1, -1.1, .3), 'Chest': (-18, -5, -4), 'fR': FR(), 'fL': FL()}), (.9, 'smooth', I)], events={'burst': .15, 'land': .78})

def tremble(t0, t1, base, hz=13):
    out = []; n = int((t1 - t0) * hz)
    for i in range(1, n):
        s_ = (1, -1)[i % 2] * 1.25 * (.55 + .45 * math.sin(i * 2.1)); out.append((t0 + (t1 - t0) * i / n, 'linear', {b: tuple(x + s_ * d for x, d in zip(tuple(v) + (0,) * (6 - len(v)), k)) for b, (v, k) in base.items()}))
    return out
WIDE = {'Torso': (6, 2, 2, -.1, -.35, .5), 'Chest': (16, 4, 4), 'Head': (0, -4, -4), **OPEN, 'ArmL': (40, 0, -82), 'ForeL': (66, 0, 0), 'hR': HR(11.4, -2.4, 12.6, 10, -14, 138), 'p:hR': (.5, -1, .3), 'fR': FR(2.9, .9, -26), 'fL': FL(-2.9, -.8, 24)}
def shake(q): return {'Chest': (q['Chest'], (.9, .6, .5)), 'Head': (q['Head'], (2.4, 2, 2.6)), 'JawR': (q['JawR'], (3, 3, 0)), 'JawL': (q['JawL'], (3, -3, 0)), 'ArmL': (q['ArmL'], (2, 0, 3)), 'ForeL': (q['ForeL'], (4, 0, 3)), 'hR': (q['hR'], (1.6, 1, 1.6, .08, .1, .04))}
COIL = {'Torso': (-13, 8, -4, .3, -1.7, .4), 'Chest': (-32, 10, -6), 'Head': (6, -14, 0), **SHUT, 'ArmL': (52, 0, 12), 'ForeL': (112, 0, 24), 'hR': HR(5.6, -4.6, .6, 20, 20, 0), 'p:hR': (1, .5, .4), 'fR': FR(2.9, .9, -26), 'fL': FL(-2.9, -.8, 24)}
clip('roar', 2.0, [(0, 'spline', I), (.38, 'out', COIL), (.47, 'linear', {**COIL, 'Torso': (-13.5, 8, -4, .3, -1.8, .4), 'Chest': (-33, 10, -6)}), (.62, 'back', WIDE)] + tremble(.62, 1.5, shake(WIDE)) + [(1.5, 'linear', WIDE), (2.0, 'smooth', I)], events={'roar': .6})

# overhead pound with the giant fist, shared by slam and intro
UPP = {'Torso': (7, -10, 7, -.2, -.3, 1.0), 'Chest': (19, -14, 10), 'Head': (0, 16, -8), 'JawR': (-16, -18, 0), 'JawL': (-16, 18, 0), 'ArmL': (74, 0, -36), 'ForeL': (50, 0, 0), 'hR': HR(6.6, -.2, 16.2, 172, 0, 0), 'p:hR': (1, 0, .6)}
MID = {'hR': HR(6.4, -9.2, 9.5, 95, 0, 0), 'Torso': (-6, 0, 0, .1, -.7, -.2), 'Chest': (-8, 0, 0)}
DWN = {'Torso': (-23, 13, -5, .1, -1.75, -1.4), 'Chest': (-33, 14, -8), 'Head': (40, -18, 0), **OPEN, 'ArmL': (-24, 0, -46), 'ForeL': (26, 0, 0), 'hR': HR(4.6, -8.9, -.35, 6, 0, 0), 'p:hR': (1, .6, .3)}
def bounce(t, d=DWN): return [(t + .09, 'out', {'Torso': (-20, 12, -4, .1, -1.45, -1.3), 'Chest': (-29, 13, -7), 'Head': (30, -16, 6)}), (t + .24, 'smooth', {k: d[k] for k in ('Torso', 'Chest', 'Head')})]
clip('slam', 2.2, [(0, 'spline', I), (.35, 'smooth', {**COIL, 'hR': HR(8.4, -1.0, .8, -14, 0, 0), 'fR': FR(), 'fL': FL()}),
    (.85, 'out', {**UPP, 'fL': FL(), 'fR': FR()}), (1.0, 'linear', {**UPP, 'Chest': (22, -15, 11), 'hR': HR(6.6, .5, 16.0, 180, 0, 0), 'fL': FL(z=-1.6, y=1.0, rx=12)}), (1.08, 'linear', MID),
    (1.15, 'linear', {**DWN, 'fL': FL(z=-2.8), 'fR': FR(z=.9, rx=-12)})] + bounce(1.15) + [(1.55, 'linear', {**DWN, **SHUT, 'fL': FL(z=-2.8), 'fR': FR(z=.9, rx=-12)}),
    (1.85, 'smooth', {'Torso': (-6, -2, 0, .1, -.6, -.2), 'Chest': (-6, 0, 0), 'Head': (14, 0, 0), 'hR': HR(7.0, -5.6, 2.2, 14), 'fL': FL(z=-1.6, y=.8), 'fR': FR()}), (2.2, 'smooth', I)], events={'whoosh': 1.02, 'hit': 1.15})
RUSH = {'Torso': (-24, -18, 0, .1, -1.2, -.8), 'Chest': (-26, 14, -6), 'Head': (44, 10, 8), **OPEN, 'ArmL': (-44, 0, -34), 'ForeL': (40, 0, 0), 'hR': HR(5.6, -11.2, 3.4, 84, 4, 0), 'p:hR': (1, .7, .2)}
clip('charge', CHARGE, [(0, 'spline', I), (.3, 'smooth', {'Torso': (-4, -8, -2, .1, -.8, .8), 'Chest': (-6, -8, -4), 'Head': (12, 10, 0), 'hR': HR(8.0, -6.4, 1.8, 24)}), (.42, 'in', {'hR': HR(8.0, -7.2, 0, 0), 'Chest': (-20, -4, -4)}),       # claws in, drags himself taut
    (.85, 'smooth', {'Torso': (-6, -20, -3, .3, -1.4, 1.6), 'Chest': (-24, -20, -6), 'Head': (26, 36, 0), 'JawR': (-10, -12, 0), 'JawL': (-10, 12, 0), 'ArmL': (48, 0, -30), 'hR': HR(8.6, -1.2, 0, 0), 'fR': FR(z=1.5), 'fL': FL()}),
    (1.0, 'linear', {'Torso': (-6, -21, -3, .3, -1.5, 1.7), 'Chest': (-25, -21, -6), 'hR': HR(8.7, -.6, 0, 0), 'fL': FL(), 'fR': FR(z=1.5)}),
    (1.14, 'out', {**RUSH, 'fL': FL(z=-3.0, y=.5, rx=10), 'fR': FR(z=2.4, rx=-32)}), (1.29, 'spline', {'fL': FL(z=-.3), 'fR': FR(z=1.6, y=1.8, rx=-40), 'Torso': (-24, -14, 2, .1, -1.4, -.8)}),
    (1.44, 'spline', {'fL': FL(z=2.5, rx=-32), 'fR': FR(z=-3.0, y=.5, rx=10), 'Torso': (-24, -8, 2, .1, -1.1, -.8)}), (1.6, 'spline', {'fL': FL(z=1.6, y=1.8, rx=-40), 'fR': FR(z=-.3), 'Torso': (-24, -14, 0, .1, -1.4, -.8)}),
    (1.78, 'spline', {**RUSH, 'fL': FL(z=-3.0, y=.5, rx=10), 'fR': FR(z=2.4, rx=-32)}), (1.9, 'smooth', {'Torso': (-25, -18, 0, .1, -1.4, -.8), 'fL': FL(z=-2.5)}), (CHARGE, 'linear', {**RUSH, 'Torso': (-25, -18, 0, .1, -1.4, -.8), 'fL': FL(z=-2.5), 'fR': FR(z=2.4, rx=-32)})], events={'step': .42, 'hit': 1.0})
SKY = {'Torso': (9, 0, 4, 0, -.2, .8), 'Chest': (22, 2, 6), 'Head': (14, 0, -4), 'JawR': (-34, -38, 0), 'JawL': (-34, 38, 0), 'ArmL': (165, 0, -34), 'ForeL': (16, 0, 0), 'hR': HR(9.4, -2.0, 15.2, 150, 0, 24), 'p:hR': (1, -.4, .4)}
clip('rain', 2.2, [(0, 'spline', I), (.75, 'smooth', {**COIL, 'fR': FR(), 'fL': FL()}), (1.05, 'linear', {**COIL, 'Torso': (-14, 8, -4, .3, -1.85, .4), 'Chest': (-34, 10, -6), 'fR': FR(), 'fL': FL()}), (1.22, 'back', SKY)] + tremble(1.22, 1.7, shake(SKY)) + [(1.7, 'linear', SKY), (2.2, 'smooth', I)], events={'whoosh': 1.08, 'hit': 1.2})
# summon: drives the claws into the ground and rips it open
clip('summon', 2.2, [(0, 'spline', I), (.38, 'out', {'Torso': (0, -8, 2, 0, -.5, .6), 'Chest': (6, -10, 6), 'Head': (6, 10, 0), 'ArmL': (60, 0, -30), 'hR': HR(7.6, -4.6, 8.5, 110), 'p:hR': (1, .2, .6)}),
    (.52, 'in', {'Torso': (-20, 8, -5, .2, -1.7, -.9), 'Chest': (-28, 8, -8), 'Head': (34, -10, 0), 'ArmL': (-10, 0, -40), 'hR': HR(6.2, -7.2, -1.9, 0), 'p:hR': (1, .6, .4)}),
    (.92, 'linear', {'Torso': (-21, 7, -4, .2, -1.85, -.8), 'Chest': (-29, 6, -8), 'Head': (30, -8, 6), 'JawR': (-12, -10, 0), 'JawL': (-12, 10, 0), 'hR': HR(6.2, -7.0, -1.8, 6)}),
    (1.12, 'back', {'Torso': (4, -6, 3, 0, -.4, .7), 'Chest': (13, -10, 8), 'Head': (6, 8, -4), **OPEN, 'ArmL': (70, 0, -64), 'ForeL': (70, 0, 0), 'hR': HR(9.4, -7.2, 9.0, 104, -20, 0), 'p:hR': (1, -.4, .4)}),
    (1.5, 'linear', {'Torso': (4, -7, 3, 0, -.45, .75), 'Chest': (14, -11, 8), 'Head': (4, 9, 4), 'hR': HR(9.5, -7.0, 9.3, 108, -20, 0)}), (2.2, 'smooth', I)], events={'step': .52, 'hit': 1.1})

# death: reels, catches himself on the fist, pushes up once more, the arm gives way
KN = {'fR': FR(2.4, 3.4, -12, .5, -66), 'fL': FL(-2.4, 3.1, 12, .5, -66)}
clip('death', DEATH, [(0, 'spline', I), (.2, 'out', {'Torso': (8, 12, 6, -.4, -.7, 1.1), 'Chest': (18, 14, 8), 'Head': (22, -16, -16), **OPEN, 'ArmL': (90, 0, -70), 'hR': HR(10.4, -1.6, 3.6, 10, 0, 40), 'fR': FR(), 'fL': FL(z=-.7)}),
    (.55, 'smooth', {'Torso': (-6, 0, -8, .8, -1.2, .9), 'Chest': (-12, 0, -8), 'Head': (18, 10, 14), 'JawR': (-12, -12, 0), 'JawL': (-12, 12, 0), 'ArmL': (30, 0, -30), 'hR': HR(8.6, -4.6, 0), 'fL': FL(z=.4), 'fR': FR(z=1.2)}),
    (.9, 'in', {'Torso': (-22, 4, -8, .5, -3.4, .8), 'Chest': (-26, 4, -10), 'Head': (4, 0, 10), 'ArmL': (40, 0, -20), 'hR': HR(8.6, -4.6, 0), **KN}),
    (1.35, 'smooth', {'Torso': (-10, 2, -3, .2, -3.0, .9), 'Chest': (-8, 0, -2), 'Head': (26, -8, -10), **OPEN, 'ArmL': (76, 0, -40), 'hR': HR(8.6, -4.6, 0), 'p:hR': (1, .3, .5), **KN}),
    (1.5, 'linear', {'Torso': (-11, 2, -4, .25, -3.05, .9), 'Head': (30, -8, -12), 'hR': HR(8.7, -4.6, 0), 'p:fR': (0, 0, -1), 'p:fL': (0, 0, -1)}),
    (1.8, 'in', {'Torso': (-78, 6, -4, .4, -3.1, -1.0), 'Chest': (-6, 4, 2), 'Head': (18, 34, 0), 'JawR': (-20, -24, 0), 'JawL': (-14, 18, 0), 'ArmL': (120, 0, -44), 'ForeL': (30, 0, 0), 'hR': HR(9.4, -8.4, -.9, 80, 0, 20), 'p:hR': (1, .3, .2), 'p:fR': (.2, -1, -.3), 'p:fL': (-.2, -1, -.3), 'fR': FR(2.4, 4.2, -12, .4, -80), 'fL': FL(-2.4, 4.0, 12, .4, -80)}),
    (1.92, 'out', {'Torso': (-75, 6, -4, .4, -2.7, -1.0), 'Head': (8, 34, 0)}), (2.04, 'in', {'Torso': (-79, 6, -4, .4, -3.2, -1.0), 'Head': (14, 38, 4), 'JawR': (-8, -10, 0), 'JawL': (-4, 6, 0)}),
    (2.28, 'linear', {'Torso': (-79, 6, -4, .4, -3.25, -1.0), 'hR': HR(9.4, -8.4, -.9, 80, 0, 20), 'fR': FR(2.4, 4.2, -12, .4, -80), 'fL': FL(-2.4, 4.0, 12, .4, -80)}),
    (DEATH, 'in', {'Torso': (-79, 6, -4, .4, -10.4, -1.0), 'hR': HR(9.4, -8.4, -8.05, 80, 0, 20), 'fR': FR(2.4, 4.2, -12, -6.75, -80), 'fL': FL(-2.4, 4.0, 12, -6.75, -80)})], events={'step': .9, 'fall': 1.8})

# --- intro: the small arm, then the giant one, then all of him
BUR = {**I, 'Torso': (-12, 0, -24, 1.4, -24, .3), 'Chest': (-10, 0, 0), 'Head': (-20, 0, 0), 'ArmL': (172, 0, 24), 'ForeL': (6, 0, 0), 'hR': HR(7, -2, -20, 170), 'fR': FR(y=-20), 'fL': FL(y=-20), 'p:hR': (1, .2, .8)}
ROAR = {**WIDE, 'fR': FR(3.0, .9, -28), 'fL': FL(-3.0, -.8, 26)}; G2 = {'fR': FR(3.0, .9, -28), 'fL': FL(-3.0, -.8, 26)}
UP2 = {**UPP, 'Torso': (10, -14, 8, -.2, -.1, 1.2), 'Chest': (24, -18, 12), 'Head': (-6, 20, -8), **OPEN, 'hR': HR(6.6, .9, 16.2, 188, 0, 0)}
clip('intro', 7.0, [(0, 'hold', BUR), (.75, 'hold', BUR),
    (.92, 'out', {'Torso': (-12, 0, -24, 1.4, -16.6, .3), 'ArmL': (176, 0, 24)}), (1.12, 'smooth', {'ArmL': (150, 0, 10), 'ForeL': (30, 0, 0)}), (1.3, 'smooth', {'Torso': (-12, 0, -22, 1.4, -16.0, .3), 'ArmL': (176, 0, 34), 'ForeL': (4, 0, 0)}),       # gropes about
    (1.44, 'in', {'ArmL': (128, 0, 6), 'ForeL': (40, 0, 0), 'hR': HR(8.6, -3, -14, 172)}), (1.5, 'linear', {'Torso': (-14, 0, -20, 1.2, -15.6, .3)}),
    (1.66, 'out', {'hR': HR(9.0, -3.4, .8, 172), 'Torso': (-12, 0, -8, .8, -13.6, .3), 'Chest': (-10, 0, 0)}), (1.8, 'linear', {'hR': HR(9.0, -3.8, 1.0, 166)}),
    (1.94, 'in', {'hR': HR(8.8, -5.0, 0, 0), 'p:hR': (1, 1, .2)}), (2.02, 'out', {'Torso': (-16, 0, -4, .5, -12.6, .3), 'Head': (-14, 0, 0)}),
    (2.5, 'smooth', {'Torso': (-16, -4, -4, .3, -2.0, .4), 'Chest': (-24, -4, -4), 'Head': (4, 0, 0), 'ArmL': (60, 0, -30), 'ForeL': (50, 0, 0), 'hR': HR(8.8, -5.0, 0, 0), 'fR': FR(3.0, .9, -28, -1.2), 'fL': FL(-3.0, -.8, 26, -1.2)}),
    (2.64, 'smooth', {'Torso': (-14, 0, -4, .3, -1.35, .4), 'Chest': (-25, 2, -5), 'Head': (0, 0, 0), 'hR': HR(8.6, -4.8, .1), **G2}),
    (2.9, 'smooth', {**COIL, **G2}), (3.2, 'linear', {**COIL, 'Torso': (-13.6, 8, -4, .3, -1.82, .4), 'Chest': (-33.5, 10, -6), **G2}),
    (3.36, 'back', {**ROAR, 'Torso': (9, 2, 2, -.1, -.15, .5)})] + tremble(3.36, 4.15, shake(ROAR), 14) + [(4.15, 'smooth', ROAR),
    (4.5, 'out', {**UPP, 'hR': HR(7.4, -.4, 15.0, 165), **G2}), (4.62, 'linear', {**MID}), (4.7, 'linear', {**DWN, 'hR': HR(6.6, -7.8, -.2, 6), **G2})] + bounce(4.7)[:1] +
    [(5.18, 'out', {**UP2, **G2}), (5.3, 'linear', {**UP2, 'Chest': (26, -19, 13), 'hR': HR(6.6, 1.3, 16.0, 192), 'fL': FL(-3.0, -1.6, 24, 1.2, 12), 'fR': FR(3.0, .9, -28)}), (5.38, 'linear', MID),
    (5.46, 'linear', {**DWN, 'hR': HR(4.8, -9.0, -.9, 6), 'fL': FL(-3.0, -2.6, 24), 'fR': FR(3.0, 1.0, -28, 0, -12)})] + bounce(5.46) +
    [(5.95, 'linear', {**DWN, 'Head': (46, -14, 8), 'JawR': (-14, -16, 0), 'JawL': (-14, 16, 0), 'hR': HR(4.8, -9.0, -.9, 6), 'fL': FL(-3.0, -2.6, 24), 'fR': FR(3.0, 1.0, -28, 0, -12)}),
    (6.3, 'smooth', {'Torso': (-6, -4, 0, .1, -.6, -.2), 'Chest': (-6, -4, 0), 'Head': (12, 10, 12), 'ArmL': (30, 0, -20), 'ForeL': (70, 0, 0), 'hR': HR(7.4, -5.2, 2.0, 12), 'p:hR': (1, .3, .5), 'fL': FL(-2.6, -1.7, 20, .8, 4), 'fR': FR(2.6, .8, -20)}),
    (6.55, 'in', {'hR': HR(), 'fL': FL(), 'fR': FR()}), (6.7, 'out', {'Torso': (-10, -6, -2, .1, -.95, .3), 'Chest': (-18, -5, -4), 'Head': (22, 9, 8), **SHUT}), (7.0, 'smooth', I)],
    events={'rise': .8, 'step': 1.94, 'burst': 3.2, 'roar': 3.35, 'whoosh': 4.55, 'land': 4.7, 'signature': 5.46})
if __name__ == '__main__': main(m)
