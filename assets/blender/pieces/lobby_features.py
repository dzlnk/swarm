"""Lobby features: start portal, player pads, upgrade shop, leaderboard, zombie statue. Toy-brick look."""
RED, DRED, BLUE, DBLUE, YEL, GREEN, DGREEN = '#c4281c', '#9e1f16', '#0d69ac', '#0a4f86', '#f5cd30', '#4b974b', '#287f47'
WHITE, GREY, DGREY, ORANGE, BLACK, CYAN, LIME = '#f2f3f3', '#a3a2a5', '#635f62', '#da8541', '#1b2a35', '#04afec', '#a4bd47'
F = .5   # top of the floor plates
G = .06  # seam between bricks


def build(k):
    P = 'Plastic'

    def b(name, x0, x1, y0, y1, z0, z1, color, mat=P, collide=True, seam=0, **kw):
        return k.box(name, (x1 - x0 - seam, y1 - y0 - seam, z1 - z0 - seam),
                     ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), color=color, mat=mat, collide=collide, **kw)

    def studs(x0, x1, z0, z1, y, color, pitch=2, skip=None, h=None):
        k.stud_grid('Stud', x0, x1, z0, z1, y, color, pitch=pitch, radius=pitch * .3, height=h or pitch * .1, skip=skip)

    def plate(name, x0, x1, z0, z1, color, keep):
        """Floor plate with studs, except where something stands (keep = list of x0,x1,z0,z1)."""
        b(name, x0, x1, .05, F, z0, z1, color)
        studs(x0, x1, z0, z1, F, color, 4, h=.2, skip=lambda x, z: any(a - 1.1 < x < c + 1.1 and d - 1.1 < z < e + 1.1 for a, c, d, e in keep))

    def pixels(name, rows, cols, cell, x, y, z, depth=1):
        """Brick picture in the Z/Y plane that is read from +X. Runs of one colour become one brick."""
        n = len(rows[0])
        for r, row in enumerate(rows):
            top, i = y + (len(rows) - r) * cell, 0
            while i < n:
                j = i
                while j < n and row[j] == row[i]: j += 1
                if row[i] != '.':
                    za, zb = z + (n / 2 - i) * cell, z + (n / 2 - j) * cell
                    b(name, x - depth / 2, x + depth / 2, top - cell, top, zb, za, cols[row[i]], seam=.03)
                i = j
            for i in range(n):  # studs where the cell above is empty
                if row[i] != '.' and (r == 0 or rows[r - 1][i] == '.'):
                    k.cyl('Stud', cell * .3, .16, (x, top + .08, z + (n / 2 - i - .5) * cell), color=cols[row[i]], mat=P, shadow=False)

    # ---------- 1. start portal ----------
    pads = [(-13.5, RED, 'P1'), (-4.5, BLUE, 'P2'), (4.5, GREEN, 'P3'), (13.5, YEL, 'P4')]
    plate('PortalFloor', -20, 20, 560, 584, GREY,
          [(-14, 14, 561, 565), (-7, 7, 565, 574.5), (13.5, 18.5, 568, 573), (-19.5, -14.5, 568.5, 571.5)] +
          [(x - 3.5, x + 3.5, 576.5, 583.5) for x, *_ in pads])
    for s in (-1, 1):
        lo, hi = (8, 14) if s > 0 else (-14, -8)
        b('PillarCore', lo + .2, hi - .2, F, 16.4, 561.2, 564.8, DRED)
        for i in range(8):
            cut = lo + (2 if i % 2 else 4)
            y = F + i * 2
            b('Brick', lo, cut, y, y + 2, 561, 565, RED if i % 2 else DRED, seam=G)
            b('Brick', cut, hi, y, y + 2, 561, 565, DRED if i % 2 else RED, seam=G)
        b('PillarFoot', lo - .5, hi + .5, F, F + 1.2, 560.5, 565.6, YEL)
        # stepped buttress behind the towers' outer side
        bx = (14, 17) if s > 0 else (-17, -14)
        b('Buttress', *bx, F, 6.5, 561, 565, BLUE); b('Buttress', *bx, 6.5, 7.7, 561, 565, YEL)
        k.cyl('Stud', .8, .3, (s * 15.5, 7.85, 563), color=YEL, mat=P, shadow=False)
    b('Lintel', -14, 14, 16.5, 21.5, 561, 565, BLUE)
    b('LintelTrim', -14.6, 14.6, 21.5, 22.7, 560.4, 565.6, YEL)
    for i, x in enumerate((-12, -4, 4, 12)):
        b('Battlement', x - 2, x + 2, 22.7, 25.1, 561, 565, (RED, BLUE, GREEN, YEL)[i])
        studs(x - 2, x + 2, 561, 565, 25.1, (RED, BLUE, GREEN, YEL)[i])
    for x in (-8, 0, 8):
        k.cyl('Stud', 1.1, .35, (x, 22.87, 563), color=YEL, mat=P, shadow=False)
    k.sign('StartSign', (19, 4, .5), (0, 19, 565.25), 'START', face='Back', color=RED, text_color='white', mat=P)
    # neon frame and glowing tunnel
    N = '#6bff7a'
    b('PortalFrame', -8, -7.2, F, 16.5, 564.6, 565.7, N, 'Neon', False)
    b('PortalFrame', 7.2, 8, F, 16.5, 564.6, 565.7, N, 'Neon', False)
    b('PortalFrame', -7.2, 7.2, 15.7, 16.5, 564.6, 565.7, N, 'Neon', False)
    b('PortalBack', -8, 8, F, 16.4, 561.4, 562, '#0a4f86')
    for i, c in enumerate(('#1b6fd0', '#2ba4e8', '#58d6f0', '#c8fbff')):
        w, h = 6.4 - i * 1.7, 14.4 - i * 3.3
        b('PortalGlow', -w, w, F + .2 + i * 1.3, F + .2 + i * 1.3 + h, 562 + i * .2, 562.2 + i * .2, c, 'Neon', False, shadow=False,
          light=('#6bdcff', 28, 1.5) if i == 3 else None)
    b('StartPadRim', -7, 7, F, F + .25, 566.2, 574.4, WHITE)
    b('StartPad', -6.3, 6.3, F + .1, F + .4, 566.9, 573.7, N, 'Neon')
    for i, (x, c, t) in enumerate(pads):
        b('PlayerPadRim', x - 3.4, x + 3.4, F, F + .25, 576.6, 583.4, WHITE)
        k.sign(f'PlayerPad{i + 1}', (5.6, .3, 5.6), (x, F + .27, 580), t, face='Top', color=c, text_color=BLACK if c == YEL else 'white', mat=P, collide=True)
    # MAX 4 sign
    for x in (-19, -15):
        b('SignPost', x - .5, x + .5, F, 9, 569.5, 570.5, DGREY)
        k.cyl('Stud', .35, .25, (x, 9.12, 570), color=DGREY, mat=P, shadow=False)
    b('SignBack', -19.9, -14.1, 4.4, 8.6, 570.5, 571, WHITE)
    k.sign('MaxPlayersSign', (5.2, 3.6, .3), (-17, 6.5, 571.15), 'MAX 4', face='Back', color=YEL, text_color=BLACK, mat=P)

    # ---------- 4. zombie statue, looks south ----------
    zx, zz, SK, SH = 16, 570.5, '#4b974b', '#7a4a2a'
    b('StatueBase', zx - 2.5, zx + 2.5, F, F + 1, zz - 2.5, zz + 2.5, DGREY)
    y = F + 1
    for s in (-1, 1):
        a, c = sorted((zx, zx + s * 1.9))
        dz = .4 * s
        b('ZombieLeg', a, c, y, y + 3, zz - .95 + dz, zz + .95 + dz, DBLUE, seam=G)
        b('ZombieShoe', a - .05, c + .05, y, y + .6, zz - .9 + dz, zz + 1.3 + dz, BLACK)
        a, c = sorted((zx + s * 1.9, zx + s * 3.4))
        up = 5 if s > 0 else 4.6
        b('ZombieArm', a, c, y + up, y + up + 1.4, zz + 0, zz + 4.2, SK, seam=G)
        b('ZombieSleeve', a - .06, c + .06, y + up - .08, y + up + 1.48, zz - .9, zz + 1.2, SH)
        b('ZombieEye', *sorted((zx + s * .3, zx + s * .95)), y + 7.6, y + 8.3, zz + 1.25, zz + 1.4, WHITE, collide=False)
        b('ZombiePupil', *sorted((zx + s * .3, zx + s * .6)), y + 7.6, y + 7.95, zz + 1.3, zz + 1.48, BLACK, collide=False)
    b('ZombieTorso', zx - 1.9, zx + 1.9, y + 3, y + 6.4, zz - 1, zz + 1, SH)
    b('ZombieTear', zx - 1.2, zx + .1, y + 3.4, y + 4.8, zz + .9, zz + 1.06, SK, collide=False)
    b('ZombieTear', zx + .1, zx + 1, y + 3.4, y + 4.1, zz + .9, zz + 1.06, SK, collide=False)
    b('ZombieHead', zx - 1.35, zx + 1.35, y + 6.4, y + 9, zz - 1.3, zz + 1.3, SK)
    b('ZombieHair', zx - 1.4, zx + 1.4, y + 8.5, y + 9.1, zz - 1.35, zz + .7, DGREEN)
    b('ZombieMouth', zx - .8, zx + .8, y + 6.75, y + 7.25, zz + 1.25, zz + 1.38, BLACK, collide=False)
    for x in (-.4, .3):
        b('ZombieTooth', zx + x, zx + x + .3, y + 7, y + 7.25, zz + 1.3, zz + 1.44, WHITE, collide=False)
    k.cyl('Stud', .75, .4, (zx, y + 9.3, zz - .1), color=DGREEN, mat=P, shadow=False)

    # ---------- 2. upgrade shop ----------
    plate('ShopFloor', -44, -24, 584, 620, LIME,
          [(-44, -33, 594, 610), (-32, -25, 597, 607)] + [(x - 1.6, x + 1.6, z - 1.6, z + 1.6) for x, z in ((-39, 591), (-29, 587), (-39, 613), (-29, 617))])
    b('ShopWall', -44, -43, F, 12, 594, 610, BLUE)
    b('ShopSide', -43, -38, F, 12, 594, 595, BLUE); b('ShopSide', -43, -38, F, 12, 609, 610, BLUE)
    for z in (594.5, 609.5):
        for i in range(5):
            b('ShopPost', -34.5, -33.5, F + i * 2.1, F + (i + 1) * 2.1, z - .5, z + .5, WHITE if i % 2 else RED)
    for i in range(6):  # counter of bricks
        z0 = 595 + i * 14 / 6
        b('CounterBrick', -35.4, -33.6, F, 2.2, z0, z0 + 14 / 6, YEL if i % 2 else ORANGE, seam=G)
        b('CounterBrick', -35.4, -33.6, 2.2, 3.9, z0, z0 + 14 / 6, ORANGE if i % 2 else YEL, seam=G)
    b('CounterTop', -36, -33.2, 3.9, 4.4, 595, 609, WHITE)
    for y in (4.2, 7.6):
        b('Shelf', -43, -41, y, y + .4, 595, 609, WHITE)
        for i in range(6):
            h = (1.2, 1.8, 1.4)[(i + int(y)) % 3]
            z = 596.6 + i * 2.15
            c = (RED, YEL, GREEN, CYAN, ORANGE, WHITE)[(i * 5 + int(y)) % 6]
            b('ShelfBrick', -42.7, -41.3, y + .4, y + .4 + h, z - .75, z + .75, c)
            k.cyl('Stud', .4, .2, (-42, y + .5 + h, z), color=c, mat=P, shadow=False)
    for i in range(8):  # striped roof
        c, z = (RED, WHITE)[i % 2], 593 + i * 2.25 + 1.125
        k.box('Roof', (4, 2.6, 2.25), (-42, 13.3, z), color=c, mat=P, collide=True)
        k.wedge('RoofSlope', (2.25, 2.6, 8), (-36, 13.3, z), rot=(0, -90, 0), color=c, mat=P, collide=True)
        k.box('Awning', (.5, 1.5, 2.25), (-31.95, 11.6 if i % 2 else 11.4, z), color=c, mat=P)
        k.cyl('Stud', .7, .3, (-42.7, 14.75, z), color=c, mat=P, shadow=False)
    b('SignFoot', -41.4, -40, 14.6, 15.2, 594, 610, DGREY)
    b('SignBoard', -41.2, -40.4, 15.2, 20.2, 593, 611, YEL)
    k.sign('UpgradesSign', (.4, 4, 17), (-40.25, 17.7, 602), 'UPGRADES', face='Right', color=BLUE, text_color='white', mat=P,
           light=('#ffe9a0', 20, 1))
    studs(-41.8, -39.8, 593, 611, 20.2, YEL)
    b('ShopPadRim', -32, -25, F, F + .25, 597, 607, WHITE)
    b('ShopPad', -31.4, -25.6, F + .1, F + .4, 597.6, 606.4, '#ffc53a', 'Neon')

    def pedestal(x, z, h, c):
        b('Pedestal', x - 1.6, x + 1.6, F, F + .8, z - 1.6, z + 1.6, DGREY)
        b('Pedestal', x - 1.2, x + 1.2, F + .8, F + h - .5, z - 1.2, z + 1.2, WHITE)
        b('Pedestal', x - 1.6, x + 1.6, F + h - .5, F + h, z - 1.6, z + 1.6, c)
        return F + h

    y = pedestal(-39, 591, 4, BLUE)
    pixels('Sword', ['..W..', '..WS.', '..WS.', '..WS.', '..WS.', '..WS.', 'YYYYY', '..B..', '..R..'],
           dict(W=WHITE, S=GREY, Y=YEL, B='#7a4a2a', R=RED), .75, -39, y, 591)
    y = pedestal(-29, 587, 2.4, WHITE)
    pixels('Heart', ['.RR.RR.', 'RWRRRRR', 'RRRRRRR', '.RRRRR.', '..RRR..', '...R...'], dict(R=RED, W='#ffb3ab'), .7, -29, y, 587, 1.2)
    y = pedestal(-39, 613, 4, GREEN)
    pixels('Shield', ['BBBBBB', 'BWYYWB', 'BYYYYB', 'BWYYWB', 'BWYYWB', '.BWWB.', '..BB..'], dict(B=BLUE, W=WHITE, Y=YEL), .75, -39, y, 613)
    y = pedestal(-29, 617, 2.4, ORANGE)
    pixels('Boot', ['WWWW..', '.OOO..', '.OOO..', 'YOOO..', 'YYOOOO', '.OOOOO', '.KKKKK'], dict(O=ORANGE, W=WHITE, Y=YEL, K=BLACK), .7, -29, y, 617, 1.6)

    # ---------- 3. leaderboard ----------
    plate('BoardFloor', 24, 44, 584, 620, CYAN,
          [(38.5, 43, 589, 615), (28, 32.5, 595.5, 608.5)] + [(37, 41, z - 2, z + 2) for z in (586.2, 617.8)])
    b('BoardWallCore', 40.2, 42.8, F, 18.4, 590.2, 613.8, DBLUE)
    for i in range(9):  # brick courses, front and top stay visible
        y, off = F + i * 2, 0 if i % 2 else 2
        cuts = sorted({590, 614, *[590 + off + 4 * j for j in range(7) if 590 < 590 + off + 4 * j < 614]})
        if 2 < i < 8: cuts = [590, 590 + (2 if i % 2 else 3), 614 - (2 if i % 2 else 3), 614]
        for j, (a, c) in enumerate(zip(cuts, cuts[1:])):
            b('Brick', 40, 43, y, y + 2, a, c, BLUE if (i + j) % 2 else DBLUE, seam=G)
    b('BoardFrame', 39.5, 40, 5.4, 16.4, 592, 612, YEL)
    b('LeaderboardScreen', 39.2, 39.5, 6, 15.8, 592.6, 611.4, '#12202e')
    b('BoardCap', 39.4, 43.6, 18.5, 19.5, 589.4, 614.6, YEL)
    studs(40.5, 42.5, 590, 598, 19.5, YEL); studs(40.5, 42.5, 606, 614, 19.5, YEL)
    k.sign('LeaderboardSign', (.4, 2.6, 20), (39.1, 18, 602), 'TOP SURVIVORS', face='Left', color=RED, text_color='white', mat=P,
           light=('#ffe9a0', 20, 1))
    # trophy on top of the wall
    TX, TZ, y, GO, DGO = 41.5, 602, 19.5, '#f5cd30', '#d9a520'
    for w, h, c in ((5, 1, BLACK), (3.6, .8, DGO), (1.2, 1.4, GO), (2.6, .8, DGO), (4, 1, GO), (5, 2.2, GO), (5.6, .7, DGO)):
        d = min(w, 3.8)
        b('Trophy', TX - d / 2, TX + d / 2, y, y + h, TZ - w / 2, TZ + w / 2, c); y += h
    for s in (-1, 1):
        a, c = sorted((TZ + s * 2.5, TZ + s * 4)); b('TrophyHandle', TX - .5, TX + .5, 26, 26.7, a, c, DGO)
        a, c = sorted((TZ + s * 3.3, TZ + s * 4)); b('TrophyHandle', TX - .5, TX + .5, 24.2, 26, a, c, DGO)
        a, c = sorted((TZ + s * 2, TZ + s * 4)); b('TrophyHandle', TX - .5, TX + .5, 23.5, 24.2, a, c, DGO)
    b('TrophyStar', TX - 2.2, TX - 1.85, 24.9, 26.3, TZ - .7, TZ + .7, WHITE, collide=False)
    studs(TX - 1.9, TX + 1.9, TZ - 1.9, TZ + 1.9, y, DGO, 1.9)
    # podium: 1 in the middle, seen from -X: right hand is +Z
    for z, h, c, t in ((598, 2.6, GREY, '2'), (602, 4, YEL, '1'), (606, 1.8, ORANGE, '3')):
        b('Podium' + t, 28.4, 32.4, F, F + h, z - 2, z + 2, c, seam=.04)
        n = min(h - .4, 2.4)
        k.sign('PodiumNumber' + t, (.2, n, n), (28.35, F + h / 2, z), t, face='Left', color=WHITE, text_color=BLACK, mat=P)
        studs(28.4, 32.4, z - 2, z + 2, F + h, c)
    # loose giant bricks beside the wall
    for z, cs in ((586.2, (GREEN, YEL, RED)), (617.8, (RED, WHITE, BLUE))):
        b('ToyBrick', 37, 41, F, F + 2, z - 2, z + 2, cs[0]); b('ToyBrick', 37, 41, F + 2, F + 4, z - 2, z, cs[1])
        b('ToyBrick', 37, 39, F + 4, F + 6, z - 2, z, cs[2])
        studs(37, 41, z, z + 2, F + 2, cs[0]); studs(39, 41, z - 2, z, F + 4, cs[1]); studs(37, 39, z - 2, z, F + 6, cs[2])
