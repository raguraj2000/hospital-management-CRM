"""Tone mapping and sky for the renders in work/: finish.picture(view) -> PIL image, raw data."""
import os

import numpy as np
from PIL import Image

import scene

HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get("ELEV_WORK", os.path.join(HERE, "work"))


def film(x):
    x = np.maximum(x, 0)
    return np.clip((x * (2.51 * x + .03)) / (x * (2.43 * x + .59) + .14), 0, 1) ** (1 / 2.2)


def octaves(h, w, seed, nx, ny):
    rng = np.random.default_rng(seed)
    out, amp = np.zeros((h, w), np.float32), 1.0
    for o in range(7):
        g = rng.random((ny * 2 ** o + 3, nx * 2 ** o + 3)).astype(np.float32)
        out += amp * np.asarray(Image.fromarray(g).resize((w, h), Image.BICUBIC))
        amp *= .56
    return (out - out.min()) / (out.max() - out.min())


def sky(h, w, pale):
    t = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    top, low = np.array([112, 160, 206], np.float32), np.array([226, 234, 238], np.float32)
    s = top * (1 - t ** .8) + low * t ** .8
    a, b = octaves(h, w, 5, 2, 4), octaves(h, w, 11, 5, 7)      # wide thin cloud, broken by finer cloud
    c = np.clip((a * .7 + b * .3 - .46) * 2.4, 0, 1)[..., None]
    s = s * (1 - c * .75) + np.array([248, 248, 246], np.float32) * c * .75
    return (s * (1 - pale) + 250 * pale) / 255


def smooth(rgb, mask, r):
    """Box average of the masked pixels only, r pixels each way."""
    m = np.pad(mask.astype(np.float64)[..., None], ((r + 1, r), (r + 1, r), (0, 0)))
    c = np.pad(rgb * mask[..., None].astype(np.float64), ((r + 1, r), (r + 1, r), (0, 0)))
    k, h, w = 2 * r + 1, *mask.shape
    box = lambda q: (lambda t: t[k:, k:] - t[:-k, k:] - t[k:, :-k] + t[:-k, :-k])(q.cumsum(0).cumsum(1))[:h, :w]
    return (box(c) / np.maximum(box(m), 1)).astype(np.float32)


def clean(rgb, ids):
    """Fill the odd pixel the tracer lost, and take the grain out of the glass."""
    bad = ~np.isfinite(rgb).all(-1)
    rgb = np.where(bad[..., None], 0, rgb)
    if bad.any():
        rgb = np.where(bad[..., None], smooth(rgb, ~bad, 2), rgb)
    glass = ids == scene.names["darkglass"]
    return np.where(glass[..., None], smooth(rgb, glass, 4), rgb) if glass.any() else rgb


def picture(view, exposure=.52):
    z = np.load(os.path.join(WORK, view + ".npz"))
    rgb, a, d = clean(z["rgb"], z["id"]), z["a"][..., None], z["d"][..., None]
    h, w, _ = rgb.shape
    ortho = z["cam"][0] == 0
    air = np.array([214, 224, 232], np.float32) / 255
    img = film(rgb * exposure)
    if ortho:                                                   # quiet the trees behind the building
        k = np.where(d > 240, .70, 0) * (d < 1e5)
    else:
        k = (1 - np.exp(-np.maximum(d - 90, 0) / 520)) * (d < 1e5)
    img = img * (1 - k) + air * k
    img = img * a + sky(h, w, .35 if ortho else 0) * (1 - a)
    g = (img * [.3, .59, .11]).sum(-1, keepdims=True)
    img = np.clip(g + (img - g) * 1.04, 0, 1)
    return Image.fromarray((img * 255 + .5).astype(np.uint8)), z

