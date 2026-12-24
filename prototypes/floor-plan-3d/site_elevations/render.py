"""python3 site_elevations/render.py VIEW [width] [spp] [x0 y0 x1 y1]     VIEW: west, south (orthographic), west_photo, south_photo
Builds scene.py for that view, path-traces it with pt.c (compiled on first use) and writes work/VIEW.npz.
With the four pixel numbers only that part is traced again and set into the VIEW.npz already there."""
import os
import subprocess
import sys
import tempfile

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import scene as S  # noqa: E402

WORK = os.environ.get("ELEV_WORK", os.path.join(HERE, "work"))
# orthographic frames in feet: centre along the face, half width, z range
ORTHO = {"west": (21.0, 34.0, -12.6, 25.0), "south": (22.5, 34.0, -12.6, 25.0)}


def unit(a):
    return np.array(a, float) / np.linalg.norm(a)


def look(yaw, pitch, roll=0.0):
    y, p = np.radians(yaw), np.radians(pitch)
    f = np.array([np.sin(y) * np.cos(p), np.cos(y) * np.cos(p), np.sin(p)])
    r = np.array([np.cos(y), -np.sin(y), 0])
    u = np.cross(r, f)
    q = np.radians(roll)
    return f, r * np.cos(q) + u * np.sin(q), u * np.cos(q) - r * np.sin(q)


def camera(view, w):
    sun = unit([-.62, -.62, .66]) if "west" in view else unit([-.50, -.74, .68])      # afternoon, south-west
    if view in ORTHO:
        c, half, z0, z1 = ORTHO[view]
        h = int(round(w * (z1 - z0) / (2 * half) / 2) * 2)
        f = np.array([1, 0, 0]) if view == "west" else np.array([0, 1, 0])
        r = np.cross(f, [0, 0, 1])
        eye = np.array(S.W(c, 21.75, (z0 + z1) / 2)) - f * 200 if view == "west" else np.array(S.W(21.75, c, (z0 + z1) / 2)) - f * 200
        return [0, *eye, *f, *r, 0, 0, 1, half, 0, *sun], h
    if view == "west_photo":                             # solved from the road-side photo
        eye, (f, r, u), foc, asp, zoom, up = (24.5, 103, -5.2), look(90, 6.1), 1450, .56, .84, .01
    else:                                                # solved from the south-side photo (fit: under 10 px)
        eye, (f, r, u), foc, asp, zoom, up = (72.1, 64.0, -2.3), look(45.5, 3.8), 1244, .56, 1.0, .07
    return [1, *S.W(*eye), *f, *r, *u, 1000 / foc * zoom, up, *sun], int(round(w * asp / 2) * 2)


def main():
    view, w, spp = sys.argv[1], int((sys.argv + [0, 1200])[2] if len(sys.argv) > 2 else 1200), int(sys.argv[3]) if len(sys.argv) > 3 else 16
    os.makedirs(WORK, exist_ok=True)
    exe = os.path.join(WORK, "pt")
    if not os.path.exists(exe) or os.path.getmtime(exe) < os.path.getmtime(os.path.join(HERE, "pt.c")):
        subprocess.check_call(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", os.path.join(HERE, "pt.c"), "-o", exe, "-lm"])
    S.build(view)
    cam, h = camera(view, w)
    with tempfile.TemporaryDirectory(dir=WORK) as t:
        n = S.write(t + "/s.bin")
        open(t + "/c.txt", "w").write(" ".join(f"{x:.7g}" for x in cam))
        subprocess.check_call([exe, t + "/s.bin", t + "/c.txt", t + "/o.bin", str(w), str(h), str(spp), *sys.argv[4:8]])
        d = np.fromfile(t + "/o.bin", np.float32)
    k = w * h
    new = dict(rgb=d[:3 * k].reshape(h, w, 3), a=d[3 * k:4 * k].reshape(h, w), n=d[4 * k:7 * k].reshape(h, w, 3).astype(np.float16),
               d=d[7 * k:8 * k].reshape(h, w), id=d[8 * k:9 * k].reshape(h, w).astype(np.int16))
    path = os.path.join(WORK, view + ".npz")
    if len(sys.argv) > 7:
        x0, y0, x1, y1 = (int(q) for q in sys.argv[4:8])
        cut = np.s_[y0 + 20:y1 - 20, x0 + 20:x1 - 20]                # the rim lacks neighbours for the denoiser
        old = np.load(path)
        for q in new:
            whole = old[q].copy()
            whole[cut] = new[q][cut]
            new[q] = whole
    np.savez(path, **new, cam=np.array(cam))
    print(view, w, h, "triangles", n)


if __name__ == "__main__":
    main()
