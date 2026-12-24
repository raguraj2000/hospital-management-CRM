"""Raguraj house, west and south sides: what stands on site (read off the two photos) with the first floor finished
to plan v7. Units: feet. u = south from the north outer face, v = west from the east outer face, z above first-floor FFL.
World for pt.c: X = -v (east), Y = -u (north), Z = z."""
import math
import struct

import numpy as np
from PIL import Image, ImageDraw, ImageFont

GL, CEIL, SLAB, ROOF = -10.5, 10.0, 0.5, 10.5        # ground (photo solve gives -10 to -10.5), ceiling, slab, roof top
PAR = 3.4                                              # parapet top above FFL, measured in the photos
SHUTTERS = [(1.53, 8.54), (11.77, 18.78)]              # plan v7: 7 ft each
DOOR3 = (27.0, 30.0)                                   # plan v7: 3 ft
MAIN = (17.55, 20.76)                                    # main door, along v (plan v7)
WALK_WINDOW = False                                    # opening seen on site; the owner wants it closed, as plan v7 draws it
WIN = (29.7, 33.7, 3.4, 7.0)                           # that opening (photo): v0, v1, sill, head
APEX, FOOT, SLOPE = 24.0, 43.0, 0.63                   # outside stair: top of slope, foot (v), rise per foot
SHOP_A, SHOP_B, SHOP_C = (2.2, 10.6), (15.2, 23.3), (27.8, 36.4)   # ground-floor shopfronts (photo, +/- 1 ft)
FT = "/usr/share/fonts/truetype/liberation/LiberationSans-"

tris, mats, texs, names, lights = [], [], [], {}, []


def mat(name, rgb, kind=0, p1=0.0, p2=0.0, tex=0, bump=0):
    c = [(x / 255) ** 2.2 for x in rgb]
    names[name] = len(mats)
    mats.append((*c, kind, p1, p2, tex, bump))


def picture(name, img):
    texs.append(np.asarray(img.convert("RGB")))
    mat(name, (255, 255, 255), 4, tex=len(texs) - 1)


for a in [("white", (236, 235, 230), 0, 0, .16, 0, 1), ("cream", (226, 220, 205), 0, 0, .15, 0, 1), ("blue", (22, 96, 182), 3, .35, .06, 0, 1),
          ("paleblue", (186, 208, 224), 0, 0, .18, 0, 1), ("pink", (222, 176, 190), 0, 0, .12, 0, 1), ("rose", (196, 120, 146), 0, 0, .08, 0, 1),
          ("grey", (150, 156, 162), 0, 0, .1, 0, 1), ("charcoal", (62, 68, 76), 3, .4, .05, 0, 1), ("concrete", (170, 166, 158), 0, 0, .15, 0, 1),
          ("granite", (92, 92, 96), 3, .18, 0, 0, 6), ("teak", (120, 72, 38), 3, .3, 0, 0, 4), ("oak", (164, 112, 66), 0, 0, 0, 0, 4),
          ("brown", (74, 34, 26), 3, .22), ("alu", (186, 190, 194), 6, .28), ("steel", (214, 218, 222), 6, .10), ("black", (24, 25, 28), 3, .3),
          ("glass", (226, 238, 240), 1), ("darkglass", (92, 112, 124), 1), ("navy", (22, 34, 70), 3, .2), ("shutter", (176, 184, 192), 3, .32, 0, 0, 0),
          ("shutterblue", (70, 122, 172), 3, .32), ("sheet", (74, 134, 178), 3, .34, 0, 0, 6), ("post", (24, 118, 214), 3, .25), ("postw", (232, 230, 226), 3, .3),
          ("earth", (178, 150, 116), 0, 0, 0, 0, 3), ("paving", (120, 112, 104), 3, .4, 0, 0, 5), ("kota", (132, 138, 130), 3, .3, 0, 0, 5), ("asphalt", (104, 103, 102), 0, 0, 0, 0, 3),
          ("grass", (128, 132, 66), 5, 0, 0, 0, 6), ("plaster", (178, 174, 166), 0, 0, .35, 0, 1), ("leaf1", (92, 128, 46), 5, 0, 0, 0, 6), ("leaf2", (120, 150, 58), 5, 0, 0, 0, 6), ("leafd", (62, 98, 40), 5, 0, 0, 0, 6), ("palm", (84, 116, 52), 5, 0, 0, 0, 6),
          ("bark", (112, 92, 74), 0, 0, 0, 0, 4), ("lamp", (255, 226, 178), 2, 5.0), ("tube", (240, 246, 255), 2, 7.0), ("dark", (34, 32, 32)), ("terracotta", (178, 92, 58), 0, 0, 0, 0, 6),
          ("tank", (240, 241, 240), 3, .3), ("box", (168, 128, 84)), ("red", (176, 40, 36), 3, .25), ("rubber", (26, 26, 27))]:
    mat(*a)


def lamp(u, v, z, hu, hv, hz, power, warm=True):
    c = (1.0, .80, .56) if warm else (.92, .97, 1.0)
    lights.append((-v, -u, z, hv, hu, hz, *(power * x for x in c)))


def W(u, v, z):
    return (-v, -u, z)


def tri(a, b, c, m, uv=(0, 0, 0, 0, 0, 0)):
    tris.append((*W(*a), *W(*b), *W(*c), *uv, float(names[m])))


def quad(a, b, c, d, m):
    """Corners in order; pictures map a = top left, b = top right, c = bottom right, d = bottom left."""
    tri(a, b, c, m, (0, 0, 1, 0, 1, 1))
    tri(a, c, d, m, (0, 0, 1, 1, 0, 1))


def box(m, u0, u1, v0, v1, z0, z1):
    p = lambda i, j, k: ((u0, u1)[i], (v0, v1)[j], (z0, z1)[k])
    for a, b, c, d in [((0, 0, 0), (0, 0, 1), (0, 1, 1), (0, 1, 0)), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0)), ((0, 0, 0), (0, 0, 1), (1, 0, 1), (1, 0, 0)),
                       ((0, 1, 0), (0, 1, 1), (1, 1, 1), (1, 1, 0)), ((0, 0, 0), (0, 1, 0), (1, 1, 0), (1, 0, 0)), ((0, 0, 1), (0, 1, 1), (1, 1, 1), (1, 0, 1))]:
        quad(p(*a), p(*b), p(*c), p(*d), m)


def prism(m, poly, u0, u1):
    """Extrude a polygon given in (v, z), convex, along u."""
    n = len(poly)
    for u in (u0, u1):
        for i in range(1, n - 1):
            tri((u, *poly[0]), (u, *poly[i]), (u, *poly[i + 1]), m)
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        quad((u0, *a), (u1, *a), (u1, *b), (u0, *b), m)


def rod(m, a, b, r, seg=12, r2=None):
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    d /= np.linalg.norm(d) + 1e-9
    s = np.cross(d, (0, 0, 1) if abs(d[2]) < .9 else (1, 0, 0))
    s /= np.linalg.norm(s)
    t = np.cross(d, s)
    r2 = r if r2 is None else r2
    ring = lambda c, q: [tuple(c + q * (math.cos(k * 2 * math.pi / seg) * s + math.sin(k * 2 * math.pi / seg) * t)) for k in range(seg)]
    A, B = ring(a, r), ring(b, r2)
    for k in range(seg):
        j = (k + 1) % seg
        quad(A[k], A[j], B[j], B[k], m)
        tri(tuple(a), A[k], A[j], m)
        tri(tuple(b), B[k], B[j], m)


def wall(m, axis, t0, t1, a0, a1, z0, z1, holes=()):
    """Wall with openings. axis 'u': runs along u, thickness t0..t1 in v. holes: (a0, a1, z0, z1)."""
    A = sorted({a0, a1, *[min(max(h[i], a0), a1) for h in holes for i in (0, 1)]})
    Z = sorted({z0, z1, *[min(max(h[i], z0), z1) for h in holes for i in (2, 3)]})
    for i in range(len(A) - 1):
        run = None
        for k in range(len(Z) - 1):
            am, zm = (A[i] + A[i + 1]) / 2, (Z[k] + Z[k + 1]) / 2
            solid = not any(h[0] < am < h[1] and h[2] < zm < h[3] for h in holes)
            if solid:
                run = (run[0], Z[k + 1]) if run else (Z[k], Z[k + 1])
            if run and (not solid or k == len(Z) - 2):
                (box(m, A[i], A[i + 1], t0, t1, *run) if axis == "u" else box(m, t0, t1, A[i], A[i + 1], *run))
                run = None


def rolling_shutter(u0, u1, v, z0, z1, m="shutter"):
    n = round((z1 - z0) / 0.27)
    h = (z1 - z0) / n
    for i in range(n):                                  # interlocking curved slats
        z = z0 + i * h
        for k in range(4):
            a, b = k / 4, (k + 1) / 4
            q = lambda t: v + 0.075 * math.sin(math.pi * t)
            quad((u0, q(a), z + a * h * .93), (u1, q(a), z + a * h * .93), (u1, q(b), z + b * h * .93), (u0, q(b), z + b * h * .93), m)
        quad((u0, v, z + .93 * h), (u1, v, z + .93 * h), (u1, v, z + h), (u0, v, z + h), "charcoal")
    box("alu", u0, u1, v - .02, v + .14, z0, z0 + .35)
    for u in (u0 - .02, u1 - .16):
        box("charcoal", u, u + .18, v - .1, v + .18, z0, z1)
    for u in (u0 + (u1 - u0) * .28, u0 + (u1 - u0) * .72):
        rod("steel", (u - .25, v + .22, z0 + .62), (u + .25, v + .22, z0 + .62), .035)
        for s in (-.25, .25):
            rod("steel", (u + s, v + .05, z0 + .62), (u + s, v + .22, z0 + .62), .03)


def sign(text, sub, size, bg, fg, accent):
    w, h = size
    im = Image.new("RGB", size, bg)
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FT + "Bold.ttf", int(h * (.46 if sub else .52)))
    while d.textlength(text, font=f) > w * .88:
        f = f.font_variant(size=f.size - 2)
    d.text((w / 2, h * (.42 if sub else .5)), text, font=f, fill=fg, anchor="mm")
    if sub:
        d.rectangle((0, h * .74, w, h), fill=accent)
        d.text((w / 2, h * .87), sub, font=ImageFont.truetype(FT + "Bold.ttf", int(h * .17)), fill=bg, anchor="mm")
    return im


def coping_band(axis, t0, t1, a0, a1, top, depth=.8, out=.05):
    """The house's blue top band: painted face, slightly proud, with a thin weathered cap."""
    b = (lambda m, x, z: box(m, a0, a1, t0 - x, t1 + x, *z)) if axis == "u" else (lambda m, x, z: box(m, t0 - x, t1 + x, a0, a1, *z))
    b("blue", out, (top - depth, top - .08))
    b("white", out + .07, (top - .08, top))


# ------------------------------------------------------------------ building
def slotted_parapet():
    """West parapet as built: blue band and pilasters, two groups of three slots per bay."""
    pil = [0.45, 9.85, 19.25, 28.65, 38.05]
    slots = []
    for a, b in zip(pil, pil[1:]):
        for f in (.285, .73):
            c = a + (b - a) * f
            slots += [(c + d - .17, c + d + .17, 1.45, 2.42) for d in (-.67, 0, .67)]
    wall("white", "u", 43.05, 43.5, 0, 39.5, -.6, PAR - .8, slots)
    for a, b, z0, z1 in slots:                          # painted reveals read as crisp edges
        for x in (a - .05, b):
            box("cream", x, x + .05, 43.03, 43.53, z0, z1)
    coping_band("u", 43.05, 43.5, 0, 39.5, PAR)
    for p in pil:
        box("blue", p - .4, p + .4, 43.4, 43.62, 1.15, PAR - .8)
    box("white", 0, 39.5, 43.4, 43.66, .35, .55)
    box("white", 0, 39.5, 43.4, 43.60, .15, .25)


def first_floor():
    # floor slab over the shops, foot path finish
    box("concrete", 0, 39.5, 0, 43.3, -.5, -.02)
    box("concrete", 39.5, 43.3, 0, 24.2, -.5, -.02)
    box("kota", .5, 39.4, 38.7, 43.1, -.02, 0)
    box("kota", 35.6, 43.1, 0, 24.2, -.02, 0)
    # store front wall, plan v7 openings
    holes = [(a, b, 0, 8) for a, b in SHUTTERS] + [(*DOOR3, 0, 7)]
    wall("white", "u", 38.0, 38.75, 0, 32.3, 0, CEIL, holes)
    for (a, b), t in zip(SHUTTERS, ("STORE 1", "STORE 2")):
        rolling_shutter(a, b, 38.45, 0, 7.75)
        box("charcoal", a - .25, b + .25, 38.7, 39.0, 8.15, 9.65)
        picture(t, sign(t, None, (1400, 260), (28, 86, 150), (250, 250, 248), None))
        quad((a - .15, 39.02, 9.55), (b + .15, 39.02, 9.55), (b + .15, 39.02, 8.25), (a - .15, 39.02, 8.25), t)
        box("grey", a - .35, a - .04, 38.72, 38.8, 0, 8.1)       # painted shutter surround
        box("grey", b + .04, b + .35, 38.72, 38.8, 0, 8.1)
        box("grey", a - .35, b + .35, 38.72, 38.8, 7.9, 8.1)
    a, b = DOOR3
    panel_door("v", a, b, 38.45, 0, 7, "teak")
    picture("STORE 3", sign("STORE 3", None, (900, 260), (28, 86, 150), (250, 250, 248), None))
    box("charcoal", a - .55, b + .55, 38.7, 38.95, 7.45, 8.65)
    quad((a - .47, 38.97, 8.57), (b + .47, 38.97, 8.57), (b + .47, 38.97, 7.53), (a - .47, 38.97, 7.53), "STORE 3")
    for u in (10.15, 22.9, 31.4):
        wall_lamp_w(u, 38.75, 6.3)
    # painted dado line and grooves on the store wall
    for a, b in [(0, SHUTTERS[0][0] - .35), (SHUTTERS[0][1] + .35, SHUTTERS[1][0] - .35), (SHUTTERS[1][1] + .35, DOOR3[0] - .35), (DOOR3[1] + .35, 32.3)]:
        box("paleblue", a, b, 38.75, 38.79, 0, 3.6)
        box("blue", a, b, 38.75, 38.81, 3.6, 3.72)
    # north wall, inner walls that can be seen, closed shell
    wall("white", "v", 0, .75, 0, 38.75, 0, CEIL)
    wall("white", "u", 0, .75, 0, 40, 0, CEIL)
    wall("white", "v", 32.0, 32.3, 21.3, 38.75, 0, CEIL)
    wall("white", "v", 35.25, 35.8, 13.3, 22.0, 0, CEIL, [(*MAIN, 0, 7)])
    panel_door("u", *MAIN, 35.7, 0, 7, "teak", main=True)
    wall("white", "v", 39.3, 40.0, 0, 13.3, 0, CEIL)     # kitchen south wall: solid in v7
    wall("white", "u", 12.6, 13.3, 35.25, 40, 0, CEIL)
    wall("white", "v", 35.0, 35.3, 22.0, 27.7, 0, CEIL, [(24.0, 26.6, 0, 7)])
    box("teak", 35.05, 35.15, 24.0, 26.6, 0, 7)
    wall("white", "v", 35.3, 35.6, 28, 38, 0, CEIL)
    # stair-side wall with its window (the brick wall in the photo), plastered and painted
    v0, v1, s, h = WIN
    wall("white", "v", 39.0, 39.5, 24, 38.0, PAR, ROOF, [(v0, v1, s, h)] if WALK_WINDOW else [])
    box("blue", 39.45, 39.66, APEX, 38.65, PAR - .28, PAR)         # carries the parapet line round to the stair
    box("paleblue", 39.5, 39.53, 24, 38.0, 7.75, 7.84)
    for v in (24.0, 37.05):                              # the two concrete columns, kept as pale pilasters
        box("paleblue", 39.45, 39.62, v, v + .95, PAR, ROOF)
    if WALK_WINDOW:
        window_south(v0, v1, 39.5, s, h)
    # entrance: bench, planters, lights
    box("oak", 36.3, 40.3, 13.35, 14.6, 1.3, 1.5)
    for u in (36.5, 40.0):
        box("oak", u, u + .15, 13.4, 14.5, 0, 1.3)
    for u, v in [(41.3, 1.7), (41.3, 8.2)]:
        planter(u, v, 0)
    for u, v in [(35.8, 14.8), (40.0, 24.4)]:              # wall lights where plan v7 has them
        box("lamp", u, u + .18, v - .16, v + .16, 6.1, 6.9)
        box("charcoal", u, u + .22, v - .2, v + .2, 6.9, 6.98)
        box("charcoal", u, u + .22, v - .2, v + .2, 6.02, 6.1)
        lamp(u + .3, v, 6.5, .05, .1, .3, 3)
    for u, v in [(39.0, 17.2), (41.1, 13.7), (37.4, 26.0), (37.4, 35.5)]:      # downlights, plan v7
        rod("lamp", (u, v, CEIL - .05), (u, v, CEIL - .02), .28, 20)
        rod("alu", (u, v, CEIL - .04), (u, v, CEIL - .01), .36, 20)
        lamp(u, v, CEIL - .12, .2, .2, .01, 5)
    inner_stair()
    # AC outdoor unit and rainwater pipe that are on this wall today
    box("postw", 39.62, 40.75, 39.0, 41.7, .15, 2.35), rod("charcoal", (40.75, 40.75, 1.25), (40.79, 40.75, 1.25), .92, 32)
    for k in range(9):
        r = .1 + k * .095
        for j in range(24):
            a, b = j * math.pi / 12, (j + 1) * math.pi / 12
            rod("postw", (40.82, 40.75 + r * math.cos(a), 1.25 + r * math.sin(a)), (40.82, 40.75 + r * math.cos(b), 1.25 + r * math.sin(b)), .014, 4)
    box("alu", 39.5, 40.8, 39.3, 39.4, .02, .15), box("alu", 39.5, 40.8, 41.3, 41.4, .02, .15)
    rod("postw", (39.62, 38.35, GL + .3), (39.62, 38.35, ROOF), .13, 12)
    for z in (-8, -3, 2, 7):
        box("alu", 39.5, 39.78, 38.18, 38.52, z, z + .1)


def inner_stair():
    """Stair up to the roof between the two walls, 12 treads as drawn in plan v7."""
    r = ROOF / 13
    for i in range(12):
        v = 38.0 - i * .8
        box("concrete", 32.3, 35.3, v - .85, v, max(0, i * r - .5), (i + 1) * r - .1)
        box("granite", 32.3, 35.3, v - .85, v + .07, (i + 1) * r - .1, (i + 1) * r)
    rod("steel", (32.5, 37.6, 2.9 + r), (32.5, 28.6, 2.9 + 12 * r), .07)
    lamp(33.8, 28.6, 14.5, .1, .1, .3, 14), lamp(33.8, 33, ROOF + 6.5, .4, .8, .02, 16)


def panel_door(axis, a0, a1, t, z0, z1, m, main=False):
    """axis = 'v': door in a wall facing west (runs along u); 'u': facing south (runs along v)."""
    b = (lambda m, x0, x1, d0, d1, p, q: box(m, x0, x1, t + d0, t + d1, p, q)) if axis == "v" else (lambda m, x0, x1, d0, d1, p, q: box(m, t + d0, t + d1, x0, x1, p, q))
    f = .28
    b("oak", a0, a0 + f, -.1, .36, z0, z1), b("oak", a1 - f, a1, -.1, .36, z0, z1), b("oak", a0, a1, -.1, .36, z1 - f, z1)
    b(m, a0 + f, a1 - f, 0, .14, z0 + .04, z1 - f)
    w = a1 - a0 - 2 * f
    cols = 2 if main else 1
    for c in range(cols):
        x0 = a0 + f + w * c / cols + .28
        x1 = a0 + f + w * (c + 1) / cols - .28
        for p, q in ((.5, 2.5), (2.85, 4.6), (4.95, 6.35)):
            b("oak" if main else m, x0, x1, .14, .19, z0 + p, z0 + q)
            b(m, x0 + .12, x1 - .12, .19, .235, z0 + p + .12, z0 + q - .12)
    b("steel", a0 + f + .12, a0 + f + .2, .14, .3, z0 + 2.9, z0 + 4.0)
    b("granite", a0 - .1, a1 + .1, -.1, .5, z0 - .02, z0 + .06)


def window_south(v0, v1, u, s, h):
    box("granite", u - .5, u + .22, v0 - .2, v1 + .2, s - .12, s)
    f = .17
    for a, b, p, q in [(v0, v0 + f, s, h), (v1 - f, v1, s, h), (v0, v1, s, s + f), (v0, v1, h - f, h), ((v0 + v1) / 2 - .09, (v0 + v1) / 2 + .09, s, h)]:
        box("alu", u - .3, u - .12, a, b, p, q)
    quad((u - .22, v0, h), (u - .22, v1, h), (u - .22, v1, s), (u - .22, v0, s), "darkglass")
    n = 11
    for i in range(1, n):                               # painted grille
        v = v0 + (v1 - v0) * i / n
        rod("black", (u - .03, v, s), (u - .03, v, h), .028, 6)
    for z in (s + 1.2, s + 2.4):
        box("black", u - .05, u - .01, v0, v1, z - .03, z + .03)
    box("white", u, u + 1.6, v0 - .6, v1 + .6, h + .3, h + .55)      # sunshade
    box("blue", u + 1.55, u + 1.66, v0 - .62, v1 + .62, h + .24, h + .6)
    box("dark", u - 3.6, u - 3.5, v0 - 1, v1 + 1, s - 1, h + 1)
    box("cream", u - .6, u - .45, v0 + .1, v0 + .9, s, h), box("cream", u - .6, u - .45, v1 - .9, v1 - .1, s, h)


def wall_lamp_w(u, v, z):
    box("charcoal", u - .14, u + .14, v, v + .1, z - .45, z + .45)
    rod("lamp", (u, v + .26, z - .28), (u, v + .26, z + .28), .1)
    lamp(u, v + .42, z, .05, .03, .25, 2.5)
    rod("charcoal", (u, v + .26, z + .28), (u, v + .26, z + .36), .14)
    rod("charcoal", (u, v + .26, z - .36), (u, v + .26, z - .28), .14)


def planter(u, v, z, r=.6, h=1.0, leaves=90, seed=0):
    rng = np.random.default_rng(int(u * 31 + v * 7) + seed)
    rod("terracotta", (u, v, z), (u, v, z + h), r * .7, 20, r)
    rod("terracotta", (u, v, z + h - .12), (u, v, z + h + .03), r * 1.1, 20)
    for _ in range(leaves):
        a, el, ln = rng.uniform(0, 6.283), rng.uniform(.5, 1.35), rng.uniform(.7, 1.7)
        d = np.array([math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)])
        p = np.array([u, v, z + h]) + d * ln * .55
        q = p + d * ln * .7 - np.array([0, 0, .18])
        s = np.array([-math.sin(a), math.cos(a), .1]) * .17
        m = (p + q) / 2 + np.array([0, 0, .08])
        k = rng.choice(["leaf1", "leaf2", "leafd"])
        tri(tuple(p), tuple(m + s), tuple(q), k), tri(tuple(p), tuple(q), tuple(m - s), k)


def outside_stair():
    """The stair as built: solid sloping parapet with its blue edge, open underneath, then the level parapet eastward."""
    top = lambda v: PAR - (v - APEX) * SLOPE
    for u0, u1 in [(42.95, 43.5)]:
        lo = lambda v: max(GL, top(v) - 4.9)
        vs = [APEX, (PAR - 4.9 - GL) / SLOPE + APEX, FOOT]
        for a, b in zip(vs, vs[1:]):
            prism("paleblue", [(a, top(a)), (b, top(b)), (b, lo(b)), (a, lo(a))], u0, u1)
        prism("blue", [(APEX, top(APEX) - .08), (FOOT, top(FOOT) - .08), (FOOT, top(FOOT) - .72), (APEX, top(APEX) - .72)], u0 - .04, u1 + .05)
        prism("white", [(APEX, top(APEX) + .02), (FOOT + .05, top(FOOT + .05) + .02), (FOOT + .05, top(FOOT) - .1), (APEX, top(APEX) - .08)], u0 - .1, u1 + .12)
    n, rise = 17, -GL / 17
    run = 17.0 / 16
    for i in range(1, n):
        z, v = GL + i * rise, FOOT - .8 - (i - 1) * run
        box("concrete", 39.5, 42.95, v - run - .05, v, z - rise - .35, z - .1)
        box("granite", 39.5, 42.95, v - run - .02, v + .08, z - .1, z)
        box("white", 39.5, 42.95, v - .01, v + .01, z - rise, z - .1)
    box("concrete", 39.5, 43.0, APEX - .3, FOOT - .8 - 15 * run, -.5, 0)
    # level parapet and its deep drop, flaring out at the bottom as in the photo
    prism_u = [(43.5, .55), (43.5, 0.3), (44.15, -2.1), (43.95, -2.1), (43.2, .3), (43.2, .55)]
    wall("white", "v", 42.95, 43.5, 0, APEX, .3, PAR - .7)
    for i in range(len(prism_u)):
        (ua, za), (ub, zb) = prism_u[i], prism_u[(i + 1) % len(prism_u)]
        quad((ua, 0, za), (ua, APEX - .9, za), (ub, APEX - .9, zb), (ub, 0, zb), "white")
    for v in (0, APEX - .9):
        for i in range(1, 5):
            tri((prism_u[0][0], v, prism_u[0][1]), (prism_u[i][0], v, prism_u[i][1]), (prism_u[i + 1][0], v, prism_u[i + 1][1]), "white")
    coping_band("v", 42.95, 43.5, 0, APEX, PAR, .72)
    wall("white", "u", 0, .5, 40, 43.5, -2.1, PAR)
    box("white", 43.4, 43.62, 0, APEX, .5, .68)
    box("white", 42.2, 43.1, APEX - .2, APEX + .9, GL, -1.6)     # pier under the turn
    # inner handrail
    p = lambda v: -(v - APEX) * SLOPE + 2.75
    rod("steel", (39.75, APEX + .4, p(APEX + .4)), (39.75, FOOT - 1, p(FOOT - 1)), .07)
    for v in np.linspace(APEX + 1, FOOT - 1.6, 6):
        rod("steel", (39.55, v, p(v) - .1), (39.75, v, p(v)), .035, 8)


def ground_floor():
    box("paving", -.2, 39.5, 38.2, 50.5, GL - .3, GL + .45)       # veranda floor
    box("granite", -.2, 39.5, 50.5, 50.62, GL - .3, GL + .47)
    z0 = GL + .45
    A, B, C = SHOP_A, SHOP_B, SHOP_C
    wall("white", "u", 38.0, 38.6, 0, 39.5, GL, -.5, [(*A, z0, -2.0), (*B, z0, -2.0), (*C, z0, -2.0)])
    box("rose", A[1] + .1, B[0] - .1, 38.6, 38.64, z0, -2.6)
    box("cream", B[1] + .1, C[0] - .1, 38.6, 38.64, z0, -2.6)
    box("paleblue", C[1] + .1, 39.5, 38.6, 38.64, z0, -2.6)
    for a, b, m in [(0, A[0] - .1, "grey"), (A[1] + .1, B[0] - .1, "charcoal"), (B[1] + .1, C[0] - .1, "charcoal"), (C[1] + .1, 39.5, "charcoal")]:
        box(m, a, b, 38.6, 38.68, z0, z0 + .45)
    top = -2.0
    # shop A: aluminium doors, brown boards, blue surround
    for x in (A[0], A[1] - .45):
        box("blue", x, x + .45, 38.2, 38.75, z0, top)
    box("blue", A[0], A[1], 38.2, 38.75, top - .5, top)
    a0, a1, t = A[0] + .45, A[1] - .45, top - .5
    mid = (a0 + a1) / 2
    for x0, x1 in ((a0, mid), (mid, a1)):
        for p, q in ((x0, x0 + .2), (x1 - .2, x1)):
            box("alu", p, q, 38.3, 38.5, z0, t)
        for z in (z0, z0 + 3.4, t - .2):
            box("alu", x0, x1, 38.3, 38.5, z, z + .2)
        box("brown", x0 + .2, x1 - .2, 38.36, 38.44, z0 + .2, t - .2)
        rod("steel", (mid + (.35 if x0 == mid else -.35), 38.62, z0 + 3.0), (mid + (.35 if x0 == mid else -.35), 38.62, z0 + 4.2), .05)
    # shop B: open shop, rolled shutter, counter and shelves inside
    box("cream", B[0] - .6, B[0] - .4, 27, 38.0, GL, -.6), box("cream", B[1] + .4, B[1] + .6, 27, 38.0, GL, -.6)
    box("cream", B[0] - .6, B[1] + .6, 27, 27.2, GL, -.6), box("paving", B[0] - .6, B[1] + .6, 27, 38.2, GL, z0)
    box("white", B[0] - .6, B[1] + .6, 27, 38.0, -.75, -.6)
    box("shutter", B[0], B[1], 38.0, 38.9, top - .1, top + .75)
    box("tube", B[0] + 2.4, B[1] - 2.4, 33, 33.12, -1.05, -.95)
    lamp((B[0] + B[1]) / 2, 33.06, -1.15, 1.6, .06, .02, 26, False)
    rng = np.random.default_rng(4)
    for z in (1.0, 2.6, 4.2, 5.8, 7.4):
        box("oak", B[0], B[1], 27.3, 28.7, z0 + z, z0 + z + .1)
        x = B[0] + .1
        while x < B[1] - .7:
            w = rng.uniform(.35, .95)
            box(rng.choice(["box", "blue", "red", "white", "oak", "postw", "shutterblue"]), x, x + w * .92, 27.6, 28.5, z0 + z + .1, z0 + z + rng.uniform(.6, 1.3))
            x += w
    box("oak", B[0] + .8, B[1] - 3.2, 33.6, 35.2, z0, z0 + 3.1), box("granite", B[0] + .7, B[1] - 3.1, 33.5, 35.4, z0 + 3.1, z0 + 3.25)
    # shop C: glass door and window, white lower panel
    for x in (C[0], C[1] - .35):
        box("blue", x, x + .35, 38.2, 38.75, z0, top)
    box("blue", C[0], C[1], 38.2, 38.75, top - .5, top)
    a0, a1, t = C[0] + .35, C[1] - .35, top - .5
    m = a0 + 3.5
    for x in (a0, m - .1, a1 - .2):
        box("alu", x, x + .2, 38.3, 38.5, z0, t)
    for z in (z0, z0 + 2.9, t - .2):
        box("alu", a0, a1, 38.3, 38.5, z, z + .2)
    box("white", m + .1, a1 - .2, 38.36, 38.44, z0 + .2, z0 + 2.9), box("navy", a0 + .2, m - .1, 38.36, 38.44, z0 + .2, z0 + 2.9)
    quad((a0, 38.4, t), (a1, 38.4, t), (a1, 38.4, z0 + 3), (a0, 38.4, z0 + 3), "darkglass")
    box("cream", C[0] - .5, C[1] + .5, 30, 30.2, GL, -.6), box("paving", C[0] - .5, C[1] + .5, 30, 38.2, GL, z0), box("tube", 30, 34, 34, 34.1, -1.2, -1.1), lamp(32, 34, -1.3, 2, .06, .02, 26, False)
    box("oak", C[0] + 1, C[1] - 1, 31, 32.6, z0, z0 + 2.6)
    # meter boards, notice board, switch cabinet
    for u in (1.1, 38.0):
        box("oak", u - .65, u + .65, 38.6, 38.75, z0 + 5.2, z0 + 6.7)
        for d in (-.32, .32):
            box("black", u + d - .2, u + d + .2, 38.75, 38.95, z0 + 5.6, z0 + 6.3)
            box("white", u + d - .13, u + d + .13, 38.95, 38.97, z0 + 5.95, z0 + 6.2)
    im = Image.new("RGB", (400, 620), (236, 226, 236))
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, 400, 110), fill=(120, 40, 110)), d.text((200, 55), "SERVICES", font=ImageFont.truetype(FT + "Bold.ttf", 58), fill="white", anchor="mm")
    for i in range(8):
        d.rectangle((40, 160 + i * 52, 360 - (i * 37) % 90, 178 + i * 52), fill=(130, 90, 140))
    picture("notice", im)
    box("alu", 12.35, 14.35, 38.64, 38.72, z0 + 1.6, z0 + 4.8)
    quad((12.42, 38.74, z0 + 4.73), (14.28, 38.74, z0 + 4.73), (14.28, 38.74, z0 + 1.67), (12.42, 38.74, z0 + 1.67), "notice")
    box("navy", 24.0, 26.2, 38.6, 39.1, z0 + .4, z0 + 5.2)
    # south side (photo 1): doors, slit opening, pink and pale-blue dado
    gz = GL + 6.3
    holes = [(20.0, 22.6, GL, -3.3), (12.0, 13.6, -4.9, -2.3), (4.6, 7.2, GL, -3.0)]
    wall("white", "v", 39.0, 39.5, 1.0, 38.6, GL, PAR, holes)
    for a, b, m in [(1.0, 4.6, "pink"), (7.2, 20.0, "pink"), (22.6, 23.2, "pink"), (23.2, 38.6, "paleblue")]:
        box(m, 39.5, 39.53, a, b, GL, gz if m == "pink" else GL + 5.4)
    box("rose", 39.1, 39.3, 20.0, 22.6, GL, -3.3), box("oak", 39.25, 39.4, 20.0, 20.18, GL, -3.3), box("oak", 39.25, 39.4, 22.42, 22.6, GL, -3.3)
    box("shutterblue", 39.1, 39.3, 4.6, 7.2, GL, -3.0)
    for z in np.arange(GL + .5, -3.2, .5):
        box("blue", 39.3, 39.34, 4.8, 7.0, z, z + .06)
    box("dark", 37.4, 37.5, 11, 15, GL, -1)
    for v in np.linspace(12.25, 13.35, 4):
        rod("black", (39.35, v, -4.9), (39.35, v, -2.3), .04, 6)
    box("white", 39.0, 39.5, 1.0, 38.6, -.6, -.5)
    box("concrete", 39.5, 46.6, -1, 40.0, GL - .3, GL + .3)       # raised apron along the south side
    # stainless railing on the apron edge
    for v in np.arange(1, 37.5, 5.9):
        rod("steel", (46.2, v, GL + .3), (46.2, v, GL + 3.3), .065)
    for z, r in ((3.3, .085), (2.35, .045), (1.4, .045)):
        rod("steel", (46.2, 1, GL + z), (46.2, 36.4, GL + z), r)
    # west foot path, south end panel, and veranda jamb
    wall("white", "v", 39.0, 39.5, 38.6, 43.5, -3.0, PAR - .72)
    coping_band("v", 39.0, 39.5, 38.6, 43.55, PAR, .72)
    box("paleblue", 38.9, 39.5, 38.0, 38.7, GL, -3.0)


def awning():
    """Blue profiled sheet on its two painted posts, as on site."""
    va, vb, za, zb = 43.55, 52.2, .1, -3.05
    u, p, prof = -2.9, 1.0, [(0, 0), (.32, 0), (.44, .16), (.88, .16), (1.0, 0)]
    slope = (zb - za) / (vb - va)
    while u < 41.9:
        for (a, h0), (b, h1) in zip(prof, prof[1:]):
            quad((u + a, va, za + h0), (u + b, va, za + h1), (u + b, vb, zb + h1), (u + a, vb, zb + h0), "sheet")
        u += p
    for v in (46.4, 49.2, 51.6):
        z = za + (v - va) * slope
        box("charcoal", -2.7, 41.8, v - .09, v + .09, z - .26, z - .04)
    for u in (-2.2, 10.0, 24.3, 41.2):
        a, b = (va, za - .3), (51.6, za + (51.6 - va) * slope - .3)
        rod("charcoal", (u, *a), (u, *b), .09, 8)
    for u in (10.0, 24.3):
        rod("postw", (u, 51.3, GL), (u, 51.3, GL + 3.0), .24, 24)
        rod("post", (u, 51.3, GL + 3.0), (u, 51.3, zb - .1), .19, 24)
    for u in (-2.2, 41.2):
        rod("charcoal", (u, 51.3, GL), (u, 51.3, zb - .1), .12, 12)


def litter():
    """Dry leaves lying on the awning, as in the photo."""
    rng = np.random.default_rng(12)
    n = 420
    u, t = rng.uniform(-2.7, 41.6, n), rng.uniform(0, 1, n) ** .8
    P = np.c_[u, 43.7 + 8.3 * t, .1 - 3.15 * (43.7 + 8.3 * t - 43.55) / 8.65 + .19]
    a = rng.uniform(0, 6.283, n)
    D = np.c_[np.cos(a), np.sin(a), -.36 * np.sin(a)] * rng.uniform(.10, .26, n)[:, None]
    S = np.c_[-np.sin(a), np.cos(a), -.36 * np.cos(a)] * rng.uniform(.03, .07, n)[:, None]
    leaves(P, D, S, rng.choice([names["bark"], names["box"], names["leaf2"]], n))


def roof():
    # slab as cast on site: over the rooms, 5 ft over the foot path, and over the entrance; the outside stair stays open
    box("white", 0, 32.3, 0, 43.5, CEIL, ROOF), box("white", 35.3, 39.5, 0, 43.5, CEIL, ROOF), box("white", 39.5, 43.5, 0, 23.7, CEIL, ROOF)
    box("white", 32.3, 35.3, 0, 28.4, CEIL, ROOF), box("white", 32.3, 35.3, 37.2, 43.5, CEIL, ROOF)      # opening over the inner stair
    for a in [("u", 43.5, 43.6, 0, 39.55), ("v", 39.5, 39.6, 23.7, 43.6), ("v", 43.5, 43.6, 0, 23.75), ("u", 23.7, 23.8, 39.5, 43.6)]:
        ax, t0, t1, a0, a1 = a
        (box("grey", a0, a1, t0, t1, CEIL - .02, ROOF + .12) if ax == "u" else box("grey", t0, t1, a0, a1, CEIL - .02, ROOF + .12))
    top = ROOF + 3.0
    for ax, t0, t1, a0, a1 in [("u", 43.0, 43.5, 0, 39.5), ("v", 39.0, 39.5, 23.7, 43.5), ("v", 43.0, 43.5, 0, 23.7), ("u", 23.2, 23.7, 39.5, 43.5), ("v", 0, .5, 0, 43.5), ("u", 0, .5, 0, 43.5)]:
        wall("white", ax, t0, t1, a0, a1, ROOF, top - .6)
        coping_band(ax, t0, t1, a0, a1, top, .6)
    for p in (.45, 9.85, 19.25, 28.65, 38.05):
        box("blue", p - .4, p + .4, 43.45, 43.62, ROOF + .95, top - .6)
    for v in (.6, 11.8, 23.1):
        box("blue", 43.45, 43.62, v - .4, v + .4, ROOF + .95, top - .6)
    # stair cabin (the plan's stair up needs one) and water tank moved up from the foot path
    a, b, c, d, h = 31.7, 36.2, 26.8, 38.4, ROOF + 7.6
    wall("white", "u", d - .5, d, a, b, ROOF, h, [(32.9, 35.0, ROOF + 4.6, ROOF + 6.4)])
    wall("white", "u", c, c + .5, a, b, ROOF, h)
    wall("white", "v", a, a + .5, c, d, ROOF, h)
    wall("white", "v", b - .5, b, c, d, ROOF, h, [(28.0, 31.0, ROOF, ROOF + 6.7)])
    box("teak", b - .4, b - .25, 28.0, 31.0, ROOF, ROOF + 6.7)
    for i in range(7):
        z = ROOF + 4.65 + i * .25
        quad((32.9, d - .1, z), (35.0, d - .1, z), (35.0, d - .35, z + .2), (32.9, d - .35, z + .2), "alu")
    box("grey", a - .7, b + .7, c - .7, d + .7, h, h + .35), box("blue", a - .74, b + .74, c - .74, d + .74, h + .08, h + .27)
    u, v, z = 33.9, 33.5, h + .35
    for k in range(6):
        rod("tank", (u, v, z + k * .62), (u, v, z + k * .62 + .55), 1.72, 40)
        rod("tank", (u, v, z + k * .62 + .55), (u, v, z + (k + 1) * .62), 1.78, 40)
    rod("tank", (u, v, z + 3.72), (u, v, z + 4.3), 1.72, 40, .65), rod("tank", (u, v, z + 4.3), (u, v, z + 4.6), .6, 24)
    rod("alu", (4, 41.9, ROOF), (4, 41.9, top + 3.4), .05, 8)


# ------------------------------------------------------------------ planting and surroundings
bulk = []


def leaves(P, D, S, m):
    """Many leaf blades at once: P base, D along, S half width."""
    A, B, C1, C2 = P, P + D, P + D * .45 + S, P + D * .45 - S
    w = lambda q: np.c_[-q[:, 1], -q[:, 0], q[:, 2]]
    z = np.zeros((len(P), 6))
    for t in (np.c_[w(A), w(C1), w(B), z, m], np.c_[w(A), w(B), w(C2), z, m]):
        bulk.append(t.astype(np.float32))


def foliage(P, size, rng, kinds=("leaf1", "leaf2", "leafd", "leafd")):
    n = len(P)
    a, e, ln = rng.uniform(0, 6.283, n), rng.normal(-.45, .5, n), rng.uniform(.6, 1.2, n) * size
    D = np.c_[np.cos(a) * np.cos(e), np.sin(a) * np.cos(e), np.sin(e)] * ln[:, None]
    S = np.c_[-np.sin(a), np.cos(a), rng.normal(0, .5, n)] * (ln * .2)[:, None]
    leaves(P, D, S, rng.choice([names[m] for m in kinds], n))


def tree(u, v, h, n, seed, lean=(0, 0), size=.42):
    """Neem-like tree: forked trunk, five orders of branch, leaves in drooping sprays."""
    rng = np.random.default_rng(seed)
    tips = []

    def grow(p, d, ln, r, depth):
        bend = d + rng.normal(0, .10, 3)
        bend /= np.linalg.norm(bend)
        q, e = p + d * ln * .5, p + d * ln * .5 + bend * ln * .5
        rod("bark", tuple(p), tuple(q), r, 9, r * .86), rod("bark", tuple(q), tuple(e), r * .86, 9, r * .7)
        if depth <= 2:
            tips.append(e), tips.append(q)
        if depth == 0:
            return
        for _ in range(3 if depth in (4, 2) else 2):
            k = bend + rng.normal(0, .55, 3) * np.array([1, 1, .55]) + np.array([0, 0, .10])
            grow(e, k / np.linalg.norm(k), ln * rng.uniform(.62, .90), r * rng.uniform(.55, .7), depth - 1)
    d0 = np.array([lean[0], lean[1], 1.0])
    grow(np.array([u, v, GL - .3]), d0 / np.linalg.norm(d0), h * .30, h * .026, 5)
    tips = np.array(tips)
    sprays = tips[rng.integers(0, len(tips), n // 14)] + rng.normal(0, .75, (n // 14, 3))
    k = rng.integers(0, len(sprays), n)
    foliage(sprays[k] + rng.normal(0, .42, (n, 3)) - np.array([0, 0, .25]), size, rng)


def bush(u, v, z, ru, rv, rz, n, seed, size):
    rng = np.random.default_rng(seed)
    d = rng.normal(0, 1, (n, 3))
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    lump = 1 + .22 * np.sin(d[:, 0] * 5 + seed) * np.sin(d[:, 1] * 4 + 2 * seed) + .12 * np.sin(d[:, 2] * 9 + seed)
    P = d * (rng.uniform(.55, 1, n) ** .4 * lump)[:, None] * np.array([ru, rv, rz]) + np.array([u, v, z])
    foliage(P[P[:, 2] > GL], size, rng, ("leaf1", "leafd", "leafd", "palm"))


def coconut(u, v, h, seed):
    rng = np.random.default_rng(seed)
    p, lean = np.array([u, v, GL - .2]), rng.normal(0, .05, 2)
    for i in range(12):
        q = p + np.array([lean[0] * (1 + i * .15), lean[1] * (1 + i * .15), 1]) * h / 12
        rod("bark", tuple(p), tuple(q), .5 - .02 * i, 10, .48 - .02 * i)
        p = q
    for i in range(24):
        a, up, L = i * 2.4 + rng.uniform(-.2, .2), rng.uniform(-.35, 1.0), rng.uniform(8, 11)
        d, prev = np.array([math.cos(a), math.sin(a), 0]), p
        PP, DD, SS = [], [], []
        for s in np.linspace(.04, 1, 44):
            c = p + d * L * s * math.cos(up * .6) + np.array([0, 0, L * (up * .75 * s - (.62 + .25 * up) * s * s)])
            t = c - prev
            prev = c
            ln = 2.6 * math.sin(math.pi * min(1, .12 + s * .86)) + .25
            side = np.cross(d, (0, 0, 1))
            for sg in (-1, 1):
                PP.append(c), DD.append(side * sg * ln * .8 + d * ln * .5 + np.array([0, 0, -ln * .5])), SS.append(t / (np.linalg.norm(t) + 1e-6) * .07)
        leaves(np.array(PP), np.array(DD), np.array(SS), np.full(len(PP), names["palm"]))


def neighbour():
    """The plastered two-storey house next door (east), as plain massing."""
    wall("plaster", "u", -14.7, -14, 14, 44, GL, 11.5, [(20, 24, 3, 7), (32, 36, 3, 7)])
    wall("plaster", "v", 43.3, 44, -42, -14, GL, 11.5, [(-24, -20, 3, 7), (-36, -31, 0, 7), (-26, -21, GL, -3.4)])
    box("plaster", 14, 44, -42, -14.7, 11, 11.5), box("plaster", 14, 49, -42, -13.4, -.5, 0), box("plaster", 14, 49, -42, -13.4, 10.5, 11)
    box("white", 48.6, 49, -42, -13.4, -2, 3.2), box("white", 44, 49, -13.8, -13.4, -2, 3.2), box("dark", 15, 43, -40, -16, GL, 10.4)


def site(view):
    quad((-500, -500, GL), (500, -500, GL), (500, 500, GL), (-500, 500, GL), "earth")
    ortho = view in ("west", "south")
    rng = np.random.default_rng(9)
    if not ortho:
        box("asphalt", -400, 400, 64, 84, GL - .2, GL + .06)
        box("concrete", -400, 400, 63.4, 64, GL - .2, GL + .12), box("concrete", -400, 400, 84, 84.6, GL - .2, GL + .12)
    n = 150000                                           # short dry grass in patches, away from the yard
    P = np.c_[rng.uniform(-110, 150, n), rng.uniform(-130, 62, n), np.full(n, GL)]
    patch = np.sin(P[:, 0] * .19 + 1) + np.sin(P[:, 1] * .23) + np.sin((P[:, 0] + P[:, 1]) * .11) + rng.normal(0, .55, n)
    yard = (P[:, 0] > -7) & (P[:, 0] < 62) & (P[:, 1] > -10)
    keep = (patch > .2) & ~yard
    if ortho:
        keep &= (P[:, 1] < 38) if view == "west" else (P[:, 0] < 38)
    P = P[keep]
    n = len(P)
    D = np.c_[rng.normal(0, .16, n), rng.normal(0, .16, n), rng.uniform(.18, .75, n)]
    leaves(P, D, np.c_[rng.normal(0, .022, n), rng.normal(0, .022, n), np.zeros(n)], rng.choice([names["grass"], names["grass"], names["leaf2"]], n))
    a0, a1 = {"west": (-32, 32), "south": (58, 122)}.get(view, (-62, 128))
    for i, a in enumerate(np.radians(np.arange(a0, a1, 4.6))):      # tree line behind the house: 0 = east, 90 = north
        r = 118 + 26 * rng.random()
        bush(20 - r * math.sin(a), 20 - r * math.cos(a), GL + 7, 11, 11, rng.uniform(9, 15), *((20000, 100 + i, .5) if ortho else (11000, 100 + i, .8)))
    for u, v, h, s in [(-34, -44, 34, 1), (-20, -72, 38, 2), (64, -70, 36, 3), (86, -62, 40, 4), (98, -46, 33, 5), (-52, -14, 36, 6), (33, -84, 39, 7), (6, -66, 35, 8)]:
        coconut(u, v, h, s)
    if not ortho:
        neighbour()
        for u, v, h, s in [(-22, -34, 27, 11), (66, -34, 25, 12), (-46, 4, 27, 14), (104, -20, 26, 16), (-66, 34, 28, 17), (110, 10, 26, 18)]:
            tree(u, v, h, 26000, s, size=.62)
        rod("concrete", (49, -30, GL), (49.4, -30.4, 17), .42, 10, .26)      # electric pole and lines
        box("concrete", 48.9, 49.6, -33, -27.6, 15.2, 15.6)
        for dv in (-32.6, -30.2, -28.0):
            pts = [(49.2 - 9.5 * t, dv + (dv * -1 + 1) * t, 15.7 - 2.2 * t - 9 * t * (1 - t)) for t in np.linspace(0, 1, 14)]
            for a, b in zip(pts, pts[1:]):
                rod("black", a, b, .035, 5)


def bike(u, v, yaw=0.0):
    """Parked motorcycle, simple but recognisable. Points along +v rotated by yaw."""
    c, s = math.cos(yaw), math.sin(yaw)
    z0 = GL + .45
    p = lambda a, b, z: (u + a * c + b * s, v - a * s + b * c, z0 + z)
    for b in (-2.1, 2.1):
        for k in range(20):
            a0, a1 = k * math.pi / 10, (k + 1) * math.pi / 10
            rod("rubber", p(0, b + .95 * math.cos(a0), 1 + .95 * math.sin(a0)), p(0, b + .95 * math.cos(a1), 1 + .95 * math.sin(a1)), .13, 7)
            if k % 4 == 0:
                rod("alu", p(0, b, 1), p(0, b + .85 * math.cos(a0), 1 + .85 * math.sin(a0)), .045, 6)
        rod("alu", p(-.12, b, 1), p(.12, b, 1), .22, 12)
    for a in (-.16, .16):
        rod("steel", p(a, 2.1, 1), p(a, 1.45, 3.1), .06), rod("alu", p(a, -2.1, 1), p(a, -.6, 1.2), .07), rod("black", p(a, -2.0, 1.1), p(a, -1.5, 2.4), .06)
    for a, b, z, r, q, m in [(0, .55, 2.55, .42, .5, "red"), (0, .1, 1.35, .42, .55, "charcoal"), (0, -1.0, 2.55, .32, 1.1, "black"), (0, -2.2, 2.5, .16, .35, "red")]:
        for k in range(5):
            f = -1 + 2 * k / 5
            rod(m, p(a, b + f * q, z), p(a, b + (f + .4) * q, z), r * math.sqrt(max(.1, 1 - (f + .2) ** 2 * .8)), 12)
    rod("black", p(-1.05, 1.3, 3.35), p(1.05, 1.3, 3.35), .06), rod("steel", p(0, 1.6, 2.85), p(0, 1.95, 2.85), .3, 14), rod("steel", p(.35, -.3, .9), p(.42, -2.3, 1.1), .11)


def build(view):
    slotted_parapet(), first_floor(), outside_stair(), ground_floor(), awning(), litter(), roof(), site(view)
    planter(-1.4, 49.5, GL + .45, .8, 1.3, 160), planter(26.6, 49.6, GL + .45, .8, 1.3, 160), planter(38.4, 49.4, GL + .45, .8, 1.3, 160)
    if view == "west":                                    # frame the sheet, keep the building clear
        tree(-18.5, 37, 25, 60000, 21), tree(60.5, 22, 23, 60000, 22)
    elif view == "south":
        tree(38, 66.5, 23, 60000, 23), tree(22, -17.5, 24, 60000, 24)
    elif view == "west_photo":                            # neem trees either side, as in the photo, cut back
        tree(-13, 54, 26, 80000, 25), tree(57, 47, 25, 80000, 28)
        bike(12.8, 45.6, .5), bike(21.5, 44.8, -.35)
    else:
        tree(-14, 56, 27, 80000, 25)
        bike(12.8, 45.6, .5), bike(21.5, 44.8, -.35)


def write(path):
    t = np.array(tris, np.float32)
    t = np.concatenate([t] + bulk) if bulk else t
    with open(path, "wb") as f:
        f.write(struct.pack("3i", len(t), len(mats), len(texs)))
        f.write(t.astype(np.float32).tobytes())
        for m in mats:
            f.write(struct.pack("3fi2f2i", *m))
        for x in texs:
            f.write(struct.pack("2i", x.shape[1], x.shape[0]) + x.tobytes())
        f.write(struct.pack("i", len(lights)) + np.array(lights, np.float32).tobytes())
    return len(t)
