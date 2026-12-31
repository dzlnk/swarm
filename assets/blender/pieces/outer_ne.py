"""Outer NE: downtown shopping street, old cinema, half-collapsed office tower."""
import math, random
from pieces.inner_ne import Wall, Grid, damage, pipe, ivy


def shopfront(k, w, a, b, name, sign_col, awn, trim, goods, text='white', door=1, lit='#d8a860', back='#6b4a35', torn=False, pil=True):
    """Ground floor shop, 9 high, between a and b along the wall w. The shop window is a real recess, 2.6 deep, with goods."""
    c, W = (a + b) / 2, b - a
    g = 1 if w.side in 'SW' else -1                      # door side, seen from the street
    dc = c + door * g * (W / 2 - 2.1)                     # door centre
    sa, sb = sorted((c - door * g * (W / 2 - .8), dc - door * g * 1.5))
    sc, sw = (sa + sb) / 2, sb - sa
    for u in (a + .45, b - .45)[:2 if pil else 1]:
        w.box('ShopPilaster', (.9, 6.2, 2.9), u, 3.1, -1.35, color=trim, mat='Concrete')
    w.box('ShopRiser', (sw, 1.6, 2.5), sc, .8, -1.5, color=sign_col, mat='Wood')
    w.box('DisplayBack', (sw, 5, .2), sc, 4.2, -2.55, color=lit, shadow=False)
    w.box('ShopGlass', (sw, 4.6, .15), sc, 3.9, -.5, color='plaster_blue', mat='Glass', alpha=.8, shadow=False)
    # recessed door between mullions
    w.box('Door', (2.8, 6, .3), dc, 3, -2.5, color=sign_col, mat='Wood')
    w.box('DoorGlass', (1.5, 2.6, .2), dc, 4, -2.33, color='window', mat='Glass', shadow=False)
    # fascia, sign, cornice
    w.box('Fascia', (W, 2.8, 3.2), c, 7.6, -1.3, color=trim, mat='Concrete')
    w.sign('ShopSign', (W - 1.4, 1.8, .4), c, 7.7, .2, name, color=sign_col, text_color=text)
    # awning
    ro, y = (-7, 5.8) if torn else (0, 6.05)
    w.box('Awning', (W - 1, .22, 1.9), c, y, .85, ro, 24, color=awn, mat='Fabric')
    for i in (-1, 1):
        if not (torn and i > 0): w.box('AwningStripe', (W / 4.6, .32, 1.95), c + i * W / 4.4, y + math.tan(math.radians(ro)) * -i * W / 4.4 * (1 if w.side in 'NE' else -1), .85, ro, 24, color='white', mat='Fabric', shadow=False)
    # goods: (place 0..1, width, height, colour[, lift])
    for q in goods:
        p, gw, gh, col = q[:4]; lift = q[4] if len(q) > 4 else 0
        w.box('Goods', (gw, gh, .9), sa + p * sw, 1.7 + gh / 2 + lift, -1.6, color=col, shadow=False)


def shops_north(k, R):
    """x 16..43 terrace, passage 43..58, cafe 58..70. Fronts at z -98.6 look at the street z -84."""
    F = -98.6; w = Wall(k, 'S', F); n = Wall(k, 'N', -122)
    k.box('TerraceCore', (26.8, 9, 20.6), (29.5, 4.5, -111.6), color='brick_dark', mat='Brick')
    shopfront(k, w, 16, 25, 'BOOKS', '#2f5a3a', 'green', 'white', ((.14, .7, 2.2, 'red'), (.52, 1, 1.2, 'blue'), (.82, .9, 1.6, 'yellow')), pil=False)
    shopfront(k, w, 25, 35, 'PHARMACY', 'white', 'blue', '#c9d6d8', ((.2, .9, 1.6, 'white'), (.42, .8, 2.2, 'neon_green')), text='green', lit='#bcd8cc', pil=False)
    shopfront(k, w, 35, 43, 'BARBER', 'red', 'red', 'plaster', ((.25, 1.2, 1.4, 'red'), (.75, .8, 1.5, 'white')), torn=True, door=-1)
    b1 = Grid(k, (16, 25, -122, F), 9, 5.6, 2, 'brick', 'Brick', 2, 1, trim='white', solid='WE', pw=1.2, win=(1.5, 4.7))
    b2 = Grid(k, (25, 35, -122, F), 9, 5.6, 4, 'plaster_blue', 'Concrete', 3, 1, trim='white', solid='WE', pw=.9, win=(1.5, 4.7), sills=2)
    b3 = Grid(k, (35, 43, -122, F), 9, 5.6, 3, 'plaster', 'Concrete', 2, 1, trim='brick_dark', solid='WE', pw=1.2, win=(1.5, 4.7), sills=2)
    b1.cornice('white', 1.3); b2.cornice('blue', 1.6, .8); b3.cornice('brick_dark', 1.2)
    b1.dress(R, 'S00d'); b2.dress(R, 'S20l S13d'); b3.dress(R, 'S10d')
    # side facades of the terrace
    W, E = Wall(k, 'W', 16), Wall(k, 'E', 43)
    W.sign('WallAd', (12, 6.4, .3), -109, 14.6, .1, 'READ\nMORE\nBOOKS', color='#2f5a3a', text_color='plaster')
    W.box('SideWindow', (7, 3, .3), -105.4, 5, 0, color='window'); W.box('Board', (7.8, .8, .2), -105.4, 5, .2, 6, color='wood', mat='WoodPlanks', shadow=False)
    ivy(W, ((-118.6, 6.6, 17, -1),))
    damage(E, -103.6, 13.4, 2.6, 'brick'); ivy(E, ((-118.4, 7, 17, -1),))
    pipe(E, -99.6, 8.6)
    # pharmacy cross
    w.box('NeonCross', (2.4, .8, .5), 26.2, 12.4, .5, color='neon_green', mat='Neon', light=('neon_green', 14, 1.3), shadow=False)
    w.box('NeonCross', (.8, 2.4, .6), 26.2, 12.4, .5, color='neon_green', mat='Neon', shadow=False)
    k.cyl('BarberPole', .4, 2.4, (35.45, 4.2, F + .5), color='white', shadow=False)
    k.cyl('BarberPole', .43, .7, (35.45, 4.2, F + .5), color='red', shadow=False)
    # cafe, corner house with windows on all sides
    k.box('CafeCore', (11.6, 9, 20.6), (64, 4.5, -111.6), color='plaster_green', mat='Concrete')
    shopfront(k, w, 58, 70, 'CAFE', '#b5622a', 'orange', 'white', ((.16, 1, 1.6, 'red'), (.88, 1, 1.1, 'yellow')))
    c = Grid(k, (58, 70, -122, F), 9, 5, 2, 'plaster_green', 'Concrete', 3, 3, trim='white', pw=1.1, win=(1.4, 4.2))
    c.cornice('white', 1.4, .8); c.dress(R, 'S00l W20d E10d')
    W, E = Wall(k, 'W', 58), Wall(k, 'E', 70)
    W.sign('CafeSideSign', (9, 3, .4), -106, 6.6, .25, 'HOT COFFEE', color='brick_dark', text_color='yellow')
    ivy(W, ((-118.6, 6.6, 13, -1),))
    for x, q in ((-111, E),):
        q.box('SideWindowFrame', (5, 3.8, .3), x, 5, .22, color='white'); q.box('SideWindow', (4.4, 3.2, .3), x, 5, .28, color='window')
    k.obstacle(29.5, -112, 27, 28)
    k.obstacle(64, -112, 12, 28)
    # backyards
    for x, u, col in ((37.6, 10, 'rust'),):
        k.box('Shed', (u, 5, 3.9), (x, 2.5, -124), color='concrete_dark', mat='Concrete')
        k.box('ShedRoof', (u + .4, .3, 4.6), (x, 5.5, -123.9), (-10, 0, 0), color=col, mat='CorrodedMetal')
    k.box('Dumpster', (5, 3, 3), (22, 1.6, -124), color='green', mat='Metal')
    k.box('Crates', (8, 3, 3), (64, 1.5, -124), color='wood', mat='WoodPlanks')
    # passage: paving, grass, string lights


def cinema(k, R):
    """x 98..126, z -40..-16. Front to the west (street x 84), long side to the south."""
    k.obstacle(112, -28, 28, 24)
    X = 99.6; w = Wall(k, 'W', X)
    k.box('CinemaFoyer', (9.4, 17, 24), (104.4, 8.5, -28), color='plaster', mat='Concrete')
    k.box('FoyerCornice', (10.2, 1.2, 24.6), (104.3, 17.4, -28), color='white', mat='Concrete')
    for u, h, c in ((13, 24, 'red'), (7, 29, 'plaster')):
        w.box('CinemaFacade', (u, h - 5, 2.4 if u > 7 else 3), -28, (h + 5) / 2, -1, color=c, mat='Concrete')
        w.box('FacadeCap', (u + .6, .7, 3.4), -28, h, -1, color='white', mat='Concrete')
    for u in (-39.4, -34.8, -21.2, -16.6):
        w.box('FacadeFin', (1, 18.6, 1), u, 9.3, .1, color='red', mat='Concrete')
    for u in (-37.1, -18.9):
        w.box('PosterFrame', (3, 4.8, .3), u, 3.9, .1, color='yellow')
        w.box('Poster', (2.4, 4.2, .2), u, 3.9, .22, color='orange' if u < -30 else 'blue', shadow=False)
        w.box('PosterArt', (1.3, 1.3, .2), u, 4.4, .28, 45, color='black' if u < -30 else 'yellow', shadow=False)
    # blade sign
    k.box('BladeNeon', (2.9, 15.4, .5), (98, 20.4, -28), color='neon_red', mat='Neon', shadow=False)
    for face, z in (('Front', -28.3), ('Back', -27.7)):
        k.sign('CinemaBlade', (2.4, 14.8, .4), (98, 20.4, z), 'C\nI\nN\nE\nM\nA', face, color='#5a1a1c', text_color='yellow')
    # entrance under the marquee
    w.box('EntranceDark', (12.4, 6, .3), -28, 3, .05, color='#2a1a1a')
    for u in (-32.4, -23.6):
        w.box('CinemaDoor', (3, 5.4, .3), u, 2.7, .15, color='red'); w.box('CinemaDoorGlass', (2, 3.4, .2), u, 3.2, .26, color='window', mat='Glass', shadow=False)
        w.box('Board', (4.2, .8, .2), u, 3.2, .4, R.uniform(8, 16), color='wood', mat='WoodPlanks', shadow=False)
    w.box('TicketBooth', (4, 3, 1.8), -28, 1.5, .6, color='red'); w.box('TicketGlass', (3.4, 2.4, 1.5), -28, 4.2, .5, color='#d99a45', mat='Neon', shadow=False)
    k.box('Marquee', (3.4, 2.8, 15), (98.2, 8.2, -28), color='red')
    k.sign('MarqueeSign', (.3, 2.1, 13.8), (96.45, 8.2, -28), 'LAST SHOW TONIGHT', face='Left', color='white', text_color='black')
    for s, f in ((1, 'Back'),):
        k.sign('MarqueeSide', (2.6, 2, .3), (98.2, 8.2, -28 + s * 7.5), 'CLOSED', face=f, color='white', text_color='red')
    k.box('MarqueeNeon', (3.7, .3, 15.4), (98.2, 6.75, -28), color='neon_orange', mat='Neon', light=('neon_orange', 20, 1.4), shadow=False)
    k.box('MarqueeNeon', (3.7, .25, 15.4), (98.2, 9.65, -28), color='neon_red', mat='Neon', shadow=False)
    # auditorium: brick hall with pilasters on three sides
    H = 21; ex = dict(color='brick_dark', mat='Brick')
    k.box('Auditorium', (17, H, 23), (117.5, H / 2, -28), color='brick', mat='Brick')
    k.box('HallPlinth', (17.7, 1.6, 23.7), (117.5, .8, -28), color='concrete_dark', mat='Concrete')
    k.box('HallBand', (17.5, .7, 23.5), (117.5, 14.6, -28), color='white', mat='Concrete')
    k.box('HallCornice', (18.4, 1.2, 24.6), (117.4, H + .2, -28), color='white', mat='Concrete')
    for x in (110, 117.6, 125.2): k.box('HallPier', (1.4, H - .4, 23.9), (x, H / 2 - .2, -28), **ex)
    for z in (-28,): k.box('HallPier', (4, H - .5, 1.4), (124.45, H / 2 - .25, z), **ex)
    S, N, E = Wall(k, 'S', -16.5), Wall(k, 'N', -39.5), Wall(k, 'E', 126)
    E.sign('WallMural', (8.6, 7, .3), -21.9, 8.4, .1, 'BIG\nSCREEN', color='#5a1a1c', text_color='plaster')
    S.sign('NowShowing', (14.6, 2.4, .4), 117.6, 11.6, .5, 'NOW SHOWING', color='#5a1a1c', text_color='yellow')
    for i, c in enumerate(('blue', 'yellow')):
        x = 113.8 + i * 7.6
        S.box('Poster', (5, 4.8, .3), x, 7, .1, 0, color=c, shadow=False)
        S.box('PosterArt', (2.2, 2.2, .3), x, 7.2, .18, 45 if i % 2 else 0, color=('white', 'red', 'black', 'orange')[i], shadow=False)
    for W_, u in ((S, 104.2), (N, 104.2)):
        W_.box('ExitDoor', (3.4, 6.4, .4), u, 3.2, .55, color='metal_dark', mat='Metal')
        if W_ is S: W_.box('FoyerWindow', (5, 3.2, .3), u, 12.4, .45, color='window', mat='Glass')
    N.sign('WallAd', (6, 5.6, .3), 113.8, 8, .1, 'POPCORN\n1$', color='yellow', text_color='red')
    ivy(N, ((122.4, 7, 17, 1),)); 


def shops_east(k, R):
    """Two shops z -70..-56 with fronts to the west, open court z -56..-40."""
    X = 98.6; w = Wall(k, 'W', X)
    k.box('EastCore', (24, 9, 13.8), (113.4, 4.5, -63), color='white', mat='Concrete')
    shopfront(k, w, -70, -63, 'MUSIC', '#27466e', 'yellow', 'concrete', ((.3, .8, 2.4, 'orange'), (.75, 1, 1.3, 'black')), text='yellow', pil=False)
    shopfront(k, w, -63, -56, 'FLOWERS', '#2f6a3c', 'red', 'white', ((.25, .9, 1.6, 'red'), (.75, .9, 1.3, 'yellow')))
    m = Grid(k, (X, 126, -70, -63), 9, 5.6, 4, 'brick_dark', 'Brick', 4, 2, trim='plaster', solid='S', pw=1.3, win=(1.5, 4.7), sills=2)
    f = Grid(k, (X, 126, -63, -56), 9, 5.6, 2, 'white', 'Concrete', 4, 2, trim='green', solid='N', pw=1.3, win=(1.5, 4.7))
    m.cornice('plaster', 1.5, .8); f.cornice('green', 1.4)
    m.dress(R, 'W00l W11d N10d E00d'); f.dress(R, 'W10d S30l S11d')
    S, N, E = (Wall(k, q, p) for q, p in (('S', -56), ('N', -70), ('E', 126)))
    k.obstacle(112, -63, 28, 14)
    k.box('EastPlinth', (24.4, 1.4, 14.4), (113.7, .7, -63), color='concrete_dark', mat='Concrete')
    S.sign('SideMural', (11, 4.4, .3), 109.6, 5, .1, 'FRESH FLOWERS', color='plaster_green', text_color='white')
    for q, u in ((S, 119.4), (N, 108)):
        q.box('SideWindowFrame', (4.4, 3.6, .3), u, 5, .02, color='green' if q is S else 'plaster'); q.box('SideWindow', (3.8, 3, .3), u, 5, .1, color='window', mat='Glass')
    S.sign('WallAd', (9, 5, .3), 118.4, 28.6, -6.85, 'MUSIC', color='#27466e', text_color='yellow')
    ivy(S, ((123.6, 4.6, 14, 1),)); 
    k.box('MusicBase', (24.2, 9.1, 7.2), (114.1, 4.55, -66.5), color='brick_dark', mat='Brick')
    # court
    k.box('Court', (28, .16, 15.9), (112, .08, -48), color='sidewalk', mat='Pavement')


def office(k, R):
    """x 98..126, z -126..-98. The tower stands, its front and its south-west corner have come down."""
    k.obstacle(112, -112, 28, 28)
    A, D = 'concrete', '#8d8a82'
    lo = Grid(k, (104.6, 126, -126, -110), 0, 7, 3, '#a39c8c', 'Concrete', 4, 2, pier='white', trim='concrete_dark', win=(1.8, 5.6), pw=1.3, sills=0)
    hi = Grid(k, (110, 126, -126, -111.4), 21, 7, 3, '#a39c8c', 'Concrete', 3, 2, pier='white', trim='concrete_dark', win=(1.8, 5.6), pw=1.3, sills=0)
    hi.cornice('concrete_dark', 1.6, .8)
    hi.dress(R, 'S11l W11d')
    lo.dress(R, 'E01l N10d')
    k.box('RoofCap', (12, 3, 10), (118.4, 43.4, -119), color='#a39c8c', mat='Concrete')
    # broken corner beside the upper tower
    for x, z, a, b, h in ((109.2, -118, 1.2, 14, 4.4), (107.2, -124.6, 3, 2, 3.2)):
        k.box('BrokenWall', (a, h, b), (x, 21 + h / 2, z), color=D, mat='Concrete')
    # west wing stump
    k.box('OfficeLow', (6.8, 13, 15), (101.4, 6.5, -118.4), color='brick', mat='Brick')
    k.box('LowBand', (7.2, .7, 15.6), (101.4, 7.4, -118.4), color='white', mat='Concrete')
    for x, z, a, b, h in ((98.6, -122.6, 1.2, 6, 4.6), (98.6, -118, 1.2, 3.4, 2.4)):
        k.box('BrokenWall', (a, h, b), (x, 13 + h / 2, z), color='brick', mat='Brick')
    W, S, E, N = (Wall(k, q, p) for q, p in (('W', 98), ('S', -110), ('E', 126), ('N', -125.9)))
    for y in (4.4, 10.4):
        for u in (-118.6,):
            W.box('WindowFrame', (11, 3.2, .3), u, y, .02, color='white'); W.box('WindowGlass', (10.4, 2.6, .3), u, y, .1, color='window', mat='Glass')
    W.box('Board', (5, .8, .2), -122.2, 4.4, .34, 9, color='wood', mat='WoodPlanks'); W.box('Board', (5, .8, .2), -115, 10.4, .34, -8, color='wood', mat='WoodPlanks')
    # cut open rooms on the south face
    for fl, c in enumerate(('plaster_blue', 'plaster', 'plaster_green')):
        w, u, y, a, h = lo.bay('S', 0, fl)
        w.box('Rooms', (20.4, h + 2.6, .3), 115.3, y + .3, -.2, color=c)
        for i, col, lit in (((1, '#a07a5a', 0),), ((2, '#d99a45', 1), (0, '#8a5f5f', 0)), ((1, '#a07a5a', 0),))[fl]:
            u = lo.bay('S', i, fl)[1]
            w.box('Room', (a + .1, h + 2.6, .3), u, y + .3, -.1, color=col, mat='Neon' if lit else 'SmoothPlastic', light=('window_lit', 16, 1.3) if lit else None)
        w.box('RoomDoor', (1.7, 4.2, .3), lo.bay('S', 3, fl)[1], y - .5, -.04, color='wood_dark', shadow=False)
    # broken floors reaching south, shorter the higher they are
    for fl, e in {1: [6, 10, 11], 2: [2, 7, 10], 3: [0, 3.4, 7]}.items():
        for i, L in enumerate(e):
            if L:
                x = 104.4 + i * 7.3
                k.box('FloorSlab', (7.28, .9, L + 1), (x, fl * 7 - .1, -110.5 + L / 2), color=A if (i + fl) % 2 else D, mat='Concrete')
    for x, z, h in ((125.2, -100.6, 14), (117.6, -100.8, 11), (125.2, -104.6, 20.6)):
        k.box('Column', (1.2, h, 1.2), (x, h / 2, z), color='concrete_dark', mat='Concrete')
    # fallen slabs and rubble
    for s, p, r, c in (((10, .9, 8), (104.4, 4.2, -105.5), (30, 12, 10), A), ((8, .8, 6), (113.2, 2.6, -101.8), (24, -14, -6), D), ((6.5, .8, 5), (103, 1.9, -101.4), (12, 35, -9), 'concrete_dark')):
        k.box('FallenSlab', s, p, r, color=c, mat='Concrete')
    for s, x, z, yaw in (((9, 4, 7), 103.5, -108, 200), ((8, 2.6, 5), 109.5, -103, 170), ((7, 2.2, 4.5), 119.5, -101, 185)):
        k.wedge('RubblePile', s, (x, s[1] / 2, z), (0, yaw, 0), color='concrete_dark', mat='Slate')
    for _ in range(3):
        s = R.uniform(1.2, 2.4)
        k.box('RubbleChunk', (s, s * .7, s * 1.1), (R.uniform(100, 124), s * .3, R.uniform(-105, -99.8)), (R.uniform(-25, 25), R.uniform(0, 90), R.uniform(-25, 25)),
              color=R.choice([A, 'concrete_dark', 'brick', 'plaster']), mat='Concrete')
    k.sign('OfficeSign', (9, 2.2, .5), (120.6, 3.6, -98.9), 'OFFICES', face='Back', rot=(-16, 0, -11), color='blue', text_color='white')
    ivy(N, ((122.4, 7, 22, 1),)); 


def build(k):
    R = random.Random(41)
    shops_north(k, R); shops_east(k, R); cinema(k, R); office(k, R)
