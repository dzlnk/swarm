"""Lots of the city (Roblox X/Z, studs) and limits for each piece."""
NW, NE, SW, SE = (-1, -1), (1, -1), (-1, 1), (1, 1)


def r(sx, sz, a, b, c, d):
    xs, zs = sorted((sx * a, sx * b)), sorted((sz * c, sz * d))
    return (xs[0], xs[1], zs[0], zs[1])


def inner(q): return [r(*q, 12, 74, 12, 74)]
def outer(q): return [r(*q, 12, 74, 94, 130), r(*q, 94, 130, 12, 74), r(*q, 94, 130, 94, 130)]


CITY, HALL = (-150, 150, -150, 150), (-48, 48, 552, 648)
# piece -> lots, max parts, max height
PIECES = {
    'ground': dict(lots=[CITY], parts=500, height=14),
    'streets': dict(lots=[CITY], parts=600, height=20),
    'inner_nw': dict(lots=inner(NW), parts=320, height=26), 'inner_ne': dict(lots=inner(NE), parts=320, height=26),
    'inner_sw': dict(lots=inner(SW), parts=320, height=26), 'inner_se': dict(lots=inner(SE), parts=320, height=26),
    'outer_nw': dict(lots=outer(NW), parts=340, height=26), 'outer_ne': dict(lots=outer(NE), parts=340, height=26),
    'outer_sw': dict(lots=outer(SW), parts=340, height=26), 'outer_se': dict(lots=outer(SE), parts=340, height=26),
    'lobby_shell': dict(lots=[HALL], parts=1300, height=40), 'lobby_features': dict(lots=[HALL], parts=600, height=30),
}
MAP = [p for p in PIECES if not p.startswith('lobby')]
LOBBY = [p for p in PIECES if p.startswith('lobby')]
