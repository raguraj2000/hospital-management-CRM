"""Turns the two orthographic renders into dimensioned elevation sheets, and the two photo-angle renders into pictures:
python3 sheet.py west south west_photo south_photo"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import finish
import render
import scene as S

FT = "/usr/share/fonts/truetype/liberation/LiberationSans-"
SW, SH, X0, Y0, PW = 4800, 3700, 300, 330, 3840
INK, PLAN, PHOTO, GUESS, PAPER = (38, 42, 48), (38, 42, 48), (18, 92, 176), (176, 96, 20), (252, 251, 248)
F = lambda n, b=False: ImageFont.truetype(FT + ("Bold" if b else "Regular") + ".ttf", n)


def ftin(x):
    q = round(abs(x) * 12)
    return f"{q // 12}'{q % 12}\""


LEVELS = [(S.GL, "Ground", PHOTO), (0, "First floor", PLAN), (S.PAR, "Parapet top", PHOTO), (7.0, "Door head", GUESS), (S.CEIL, "Ceiling", GUESS), (S.ROOF, "Roof slab", GUESS), (S.ROOF + 3, "Roof parapet", GUESS), (S.ROOF + 7.95, "Stair cabin", GUESS)]
FACE = {
    "west": dict(
        title="WEST ELEVATION", sub="Road side",
        chains=[("First floor", PLAN, [0, 1.53, 8.54, 11.77, 18.78, 27.0, 30.0, 32.3, 39.5, 43.5]), ("Ground floor", PHOTO, [0, *S.SHOP_A, *S.SHOP_B, *S.SHOP_C, 39.5]), ("Overall", PLAN, [0, 43.5])],
        tags=[((33.9, 20.2), (28.6, 21.6), "Stair cabin, with the water tank moved up here", GUESS), ((14.0, 12.4), (14.0, 15.6), "Roof parapet, same blue band as below", GUESS), ((22.9, 10.25), (22.9, 15.6), "Roof slab, 5 ft out over the foot path", PHOTO),
              ((5.0, 5.4), None, "Rolling shutters, 7 ft wide", PLAN), ((28.5, 4.9), None, "Store 3 door, 3 ft wide", PLAN), ((33.8, 6.2), None, "Stair up to the roof", PLAN), ((37.4, 6.2), None, "Walk path to the entrance", PLAN), ((23.6, 1.9), None, "Parapet with slots, blue band and pilasters", PHOTO),
              ((18.0, -1.3), None, "Blue sheet awning on two painted posts", PHOTO), ((4.4, -7.4), None, "Aluminium shop doors", PHOTO), ((21.4, -7.6), None, "Open shop", PHOTO), ((33.6, -5.2), None, "Glazed shopfront", PHOTO), ((41.5, -6.6), None, "Outside stair", PHOTO)]),
    "south": dict(
        title="SOUTH ELEVATION", sub="Entrance side", photo_gaps=(1, 2, 3) if S.WALK_WINDOW else (),      # the window is known from the photo only
        chains=[("First floor", PLAN, [43.5, 38.0, *((33.7, 29.7) if S.WALK_WINDOW else ()), 24.0, *S.MAIN[::-1], 13.3, 0]), ("Ground floor", PHOTO, [43.0, 24.0, 22.6, 20.0, 13.6, 12.0, 7.2, 4.6, 1.0]), ("Overall", PLAN, [43.5, 0])],
        tags=[((33.5, 20.2), (39.5, 21.6), "Stair cabin, with the water tank moved up here", GUESS), ((18.0, 12.4), (18.0, 15.6), "Roof parapet, same blue band as below", GUESS), ((8.0, 10.25), (8.0, 15.6), "Roof slab over the entrance", PHOTO),
              ((31.7, 5.6), (35.6, 5.6), "Window in the walk-path wall (not in plan v7)", PHOTO) if S.WALK_WINDOW else ((31.0, 5.6), None, "Walk-path wall, closed", PLAN), ((19.2, 4.6), None, "Main door", PLAN), ((15.4, 8.6), None, "Entrance, 7 ft x 8 ft, with its plan v7 lights", PLAN), ((6.6, 6.4), None, "Kitchen wall, no window", PLAN),
              ((11.0, 1.6), None, "Parapet with the panel hanging below it", PHOTO), ((33.0, -4.4), None, "Outside stair with sloping wall and blue edge", PHOTO), ((40.6, 1.3), (45.8, 3.6), "AC unit where it is now", PHOTO), ((49.0, -2.0), (49.0, .8), "Awning, side view", PHOTO),
              ((16.6, -6.6), None, "Ground-floor doors and pink lower wall", PHOTO), ((9.6, -8.4), None, "Steel railing", PHOTO)]),
}


def lines(z, w, h):
    """Thin outline where depth or material changes; leaves and sky are left alone."""
    d, i, a = z["d"], z["id"], z["a"]
    leaf = np.isin(i, [S.names[n] for n in ("leaf1", "leaf2", "leafd", "palm", "grass", "bark", "box")]) | (d > 240) | (a < .5)
    e = np.zeros((h, w), bool)
    dx, dy = np.abs(d[:, 2:] - 2 * d[:, 1:-1] + d[:, :-2]) > .035, np.abs(d[2:] - 2 * d[1:-1] + d[:-2]) > .035
    e[:, 1:-1] |= dx & (np.abs(d[:, 2:] - d[:, :-2]) > .03)
    e[1:-1] |= dy & (np.abs(d[2:] - d[:-2]) > .03)
    e[:, 1:] |= i[:, 1:] != i[:, :-1]
    e[1:] |= i[1:] != i[:-1]
    return e & ~leaf


def sheet(face):
    f = FACE[face]
    im, z = finish.picture(face)
    w, h = im.size
    A = np.asarray(im).astype(np.float32)
    e = lines(z, w, h)[..., None] * .42
    A = A * (1 - e) + np.array(INK) * e
    c, half, z0, z1 = render.ORTHO[face]
    k = PW / (2 * half)
    im = Image.fromarray(A.astype(np.uint8)).resize((PW, round(PW * h / w)), Image.LANCZOS)
    px = (lambda a: X0 + (a - c + half) * k) if face == "west" else (lambda a: X0 + (c + half - a) * k)
    py = lambda q: Y0 + (z1 - q) * k
    pg = Image.new("RGB", (SW, SH), PAPER)
    pg.paste(im, (X0, Y0))
    d = ImageDraw.Draw(pg)
    bot = Y0 + im.height
    # ground cut
    g = py(S.GL)
    d.rectangle((X0, g, X0 + PW, bot), fill=(214, 202, 184))
    for x in range(X0 - 120, X0 + PW, 34):
        a, b = max(x, X0), min(x + (bot - g), X0 + PW)
        if b > a:
            d.line((a, bot - (a - x), b, bot - (b - x)), fill=(168, 150, 126), width=3)
    d.line((X0, g, X0 + PW, g), fill=INK, width=9)
    d.rectangle((X0, Y0, X0 + PW, bot), outline=INK, width=3)
    # title
    d.text((X0, 150), f["title"], font=F(120, True), fill=INK, anchor="ls")
    d.text((X0 + d.textlength(f["title"], font=F(120, True)) + 50, 150), f["sub"], font=F(70), fill=(96, 102, 110), anchor="ls")
    d.text((X0, 262), "First floor finished to plan v7. Ground floor, stair and parapet as they stand today, read from the site photo.", font=F(52), fill=INK, anchor="ls")
    # levels
    xr = X0 + PW
    last = 1e9
    for q, name, col in LEVELS:
        y = py(q)
        for x in range(xr - 330, xr, 26):
            d.line((x, y, x + 14, y), fill=col, width=3)
        d.line((xr, y, xr + 60, y), fill=col, width=4)
        ty = min(y, last - 92)
        last = ty
        d.line((xr + 60, y, xr + 86, ty), fill=col, width=3)
        d.text((xr + 96, ty - 2), ("+" if q > 0 else "-" if q < 0 else "") + ftin(q), font=F(50, True), fill=col, anchor="ls")
        d.text((xr + 96, ty + 4), name, font=F(38), fill=col, anchor="lt")
    # dimension chains
    y = bot + 92
    for name, col, pts in f["chains"]:
        xs = [px(p) for p in pts]
        d.text((X0 - 24, y), name.replace(" ", "\n"), font=F(40, True), fill=col, anchor="rm", align="right", spacing=4)
        d.line((xs[0], y, xs[-1], y), fill=col, width=4)
        for x in xs:
            d.line((x, y - 36, x, y + 36), fill=col, width=3)
            d.line((x - 15, y + 15, x + 15, y - 15), fill=col, width=7)
        low = False
        for j, (a, b, p, q) in enumerate(zip(xs, xs[1:], pts, pts[1:])):
            tone = PHOTO if name == "First floor" and j in f.get("photo_gaps", ()) else col
            t = ftin(p - q)
            narrow = d.textlength(t, font=F(46, True)) > b - a - 34
            low = narrow and not low
            d.text(((a + b) / 2, y + 52 if low else y - 14), t, font=F(38 if narrow else 46, True), fill=tone, anchor="mt" if low else "ms")
        y += 166
    # numbered tags
    tf = F(44, True)
    for n, (at, to, _, col) in enumerate(f["tags"], 1):
        a, b = (px(at[0]), py(at[1])), (px((to or at)[0]), py((to or at)[1]))
        if to:
            d.line((*a, *b), fill=(255, 255, 255), width=9)
            d.line((*a, *b), fill=col, width=4)
            d.ellipse((a[0] - 10, a[1] - 10, a[0] + 10, a[1] + 10), fill=col, outline="white", width=3)
        d.ellipse((b[0] - 40, b[1] - 40, b[0] + 40, b[1] + 40), fill=col, outline="white", width=5)
        d.text(b, str(n), font=tf, fill="white", anchor="mm")
    # legend
    top, col_w, rows = y - 30, 1480, 5
    for n, (_, _, t, col) in enumerate(f["tags"], 1):
        x, yy = X0 + (n - 1) // rows * col_w, top + 34 + (n - 1) % rows * 78
        d.ellipse((x, yy - 28, x + 56, yy + 28), fill=col)
        d.text((x + 28, yy), str(n), font=F(34, True), fill="white", anchor="mm")
        d.text((x + 78, yy), t, font=F(46), fill=INK, anchor="lm")
    yy = top + 34 + rows * 78 + 34
    d.line((X0, yy - 40, SW - 300, yy - 40), fill=(200, 200, 196), width=3)
    x = X0
    for col, t in ((PLAN, "From plan v7"), (PHOTO, "From the site photo, about 1 ft either way"), (GUESS, "My assumption, please confirm")):
        d.rectangle((x, yy - 4, x + 44, yy + 40), fill=col)
        d.text((x + 62, yy + 18), t, font=F(46), fill=INK, anchor="lm")
        x += 62 + d.textlength(t, font=F(46)) + 90
    x, u = SW - 300 - 10 * k, k
    for i in range(10):
        d.rectangle((x + i * u, yy + 2, x + (i + 1) * u, yy + 22), fill=INK if i % 2 == 0 else PAPER, outline=INK, width=2)
    for i, t in ((0, "0"), (5, "5"), (10, "10 ft")):
        d.text((x + i * u, yy + 32), t, font=F(38), fill=INK, anchor="mt")
    return pg


if __name__ == "__main__":
    out = os.path.join(finish.HERE, "out", *(() if S.WALK_WINDOW else ("walk_wall_closed",)))
    os.makedirs(out, exist_ok=True)
    for v in sys.argv[1:]:
        where = finish.WORK if os.environ.get("ELEV_DRAFT") else out
        if v.endswith("_photo"):
            finish.picture(v)[0].save(os.path.join(where, v.replace("_photo", "_view.jpg")), quality=92)
        else:
            sheet(v).save(os.path.join(where, v + "_elevation.png"), optimize=True)
