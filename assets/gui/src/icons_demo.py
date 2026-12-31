from iconkit import *
def icon_cash():
    for i in range(3):
        z = -0.45 + i * 0.36
        box((1.9, 1.1, 0.3), (0.04 * i, 0, z), "#35c94a", rot=(0, 0, 8 - 6 * i), bevel=0.05)
        box((0.5, 1.14, 0.32), (0.04 * i, 0, z), "#fff2b8", rot=(0, 0, 8 - 6 * i), bevel=0.03)
def icon_star():
    shape(star_points(5, 1.0, 0.52), 0.45, color="#ffc928", bevel=0.12)
