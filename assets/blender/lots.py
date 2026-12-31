"""Pieces of every place: allowed rectangles (x0, x1, z0, z1), part and height limits."""
NW, NE, SW, SE = (-1, -1), (1, -1), (-1, 1), (1, 1)


def r(sx, sz, a, b, c, d):
    xs, zs = sorted((sx * a, sx * b)), sorted((sz * c, sz * d))
    return (xs[0], xs[1], zs[0], zs[1])


def inner(q): return [r(*q, 12, 74, 12, 74)]
def outer(q): return [r(*q, 12, 74, 94, 130), r(*q, 94, 130, 12, 74), r(*q, 94, 130, 94, 130)]


FULL, WIDE, HALL = (-150, 150, -150, 150), (-250, 250, -250, 250), (-110, 110, 490, 710)
PLACES = dict(
    City={'ground': dict(lots=[FULL], parts=500, height=14), 'streets': dict(lots=[FULL], parts=590, height=20),
          'city_backdrop': dict(lots=[WIDE], parts=230, height=120),
          **{f'{k}_{n}': dict(lots=f(q), parts=p, height=48) for n, q in dict(nw=NW, ne=NE, sw=SW, se=SE).items()
             for k, f, p in (('inner', inner, 316), ('outer', outer, 340))}},
    Frost={'frost_ground': dict(lots=[WIDE], parts=1000, height=130),
           **{f'frost_{n}': dict(lots=[r(*q, 10, 134, 10, 134)], parts=740, height=70) for n, q in dict(nw=NW, ne=NE, sw=SW, se=SE).items()}},
    Inferno={'inferno_ground': dict(lots=[WIDE], parts=1000, height=130),
             **{f'inferno_{n}': dict(lots=[r(*q, 10, 134, 10, 134)], parts=740, height=70) for n, q in dict(nw=NW, ne=NE, sw=SW, se=SE).items()}},
    Lobby={'lobby_land': dict(lots=[HALL], parts=1250, height=70), 'lobby_gates': dict(lots=[(-62, 62, 508, 552)], parts=520, height=45),
           'lobby_shops': dict(lots=[(-88, -26, 556, 652), (26, 88, 604, 652)], parts=650, height=40),
           'lobby_center': dict(lots=[(26, 88, 556, 604), (-26, 26, 556, 690), (-88, 88, 652, 690)], parts=560, height=40)})
PIECES = {n: d for p in PLACES.values() for n, d in p.items()}
PLACE_OF = {n: p for p, d in PLACES.items() for n in d}
CITY = FULL
