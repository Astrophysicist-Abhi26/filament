"""Redraws the icon, a cartoon spiral galaxy with a flying X-ray photon: docs/icon.svg, the PNGs and the Android launcher layers.
Needs: pip install resvg-py     Run from the repository root: python tools/make_art.py     (The avatar is in make_avatar.py.)"""
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT, RES = os.path.join(ROOT, "docs"), os.path.join(ROOT, "android", "app", "src", "main", "res", "drawable")
INK, BG, CYAN, PINK, SUN = "#1B0D35", "#3A1A78", "#4FD8FF", "#FF5CA8", "#FFD447"


def arm(phase, r=30, turns=0.8, cx=52, cy=55, tilt=-0.45, squash=0.72, n=34):
    pts = []
    for k in range(n + 1):
        t = k / n
        a, q = phase + turns * 2 * math.pi * t, r * (0.2 + 0.8 * t)
        x, y = q * math.cos(a), q * math.sin(a) * squash
        pts.append((cx + x * math.cos(tilt) - y * math.sin(tilt), cy + x * math.sin(tilt) + y * math.cos(tilt)))
    return "M" + "L".join(f"{x:.2f},{y:.2f}" for x, y in pts)


PHOTON = "M67,39" + "".join(f"q2.1,{-7 if k % 2 == 0 else 1.4} 4.2,{-2.4}" for k in range(4))
A, B = arm(0.5), arm(0.5 + math.pi)
# (path, colour, stroke width), on Android's 108 x 108 launcher grid
STROKES = [(A, INK, 11), (B, INK, 11), (PHOTON, INK, 7), (A, CYAN, 6.6), (B, PINK, 6.6), (PHOTON, SUN, 3.6)]


def fg(mono=False):
    todo = [(A, "#FFFFFF", 6.6), (B, "#FFFFFF", 6.6), (PHOTON, "#FFFFFF", 3.6)] if mono else STROKES
    return todo, [(52, 55, 9, "#FFFFFF" if mono else INK), (52, 55, 9 if mono else 6.6, "#FFFFFF" if mono else "#FFF3C4")]


def svg(rounded=True, zoom=1.45):
    s, c = fg()
    body = "".join(f'<path d="{d}" fill="none" stroke="{k}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>' for d, k, w in s)
    body += "".join(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{k}"/>' for x, y, r, k in c)
    rays = "".join(f'<path d="M54 54L{54 + 90 * math.cos(a):.1f} {54 + 90 * math.sin(a):.1f}L{54 + 90 * math.cos(a + .2):.1f} {54 + 90 * math.sin(a + .2):.1f}Z" fill="#4D2596"/>' for a in [k * math.pi / 8 for k in range(16)])
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 108 108"><defs><clipPath id="c"><rect width="108" height="108" rx="{24 if rounded else 0}"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><rect width="108" height="108" fill="{BG}"/>{rays}<g transform="translate(54 54) scale({zoom}) translate(-55 -51)">{body}</g></g></svg>')


def vector(mono=False):
    s, c = fg(mono)
    o = ['<?xml version="1.0" encoding="utf-8"?>', '<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="108dp" android:height="108dp" android:viewportWidth="108" android:viewportHeight="108">']
    o += [f'  <path android:strokeColor="{k}" android:strokeWidth="{w}" android:strokeLineCap="round" android:strokeLineJoin="round" android:pathData="{d}"/>' for d, k, w in s]
    o += [f'  <path android:fillColor="{k}" android:pathData="M{x - r},{y}a{r},{r} 0 1,0 {2 * r},0a{r},{r} 0 1,0 {-2 * r},0"/>' for x, y, r, k in c]
    return "\n".join(o + ["</vector>", ""])


if __name__ == "__main__":
    import resvg_py
    with open(os.path.join(OUT, "icon.svg"), "w") as f:
        f.write(svg())
    for name, size, s in (("icon-192.png", 192, svg()), ("icon-512.png", 512, svg()), ("icon-maskable-512.png", 512, svg(False, 1.05)), ("apple-touch-icon.png", 180, svg(False, 1.3))):
        with open(os.path.join(OUT, name), "wb") as f:
            f.write(bytes(resvg_py.svg_to_bytes(svg_string=s, width=size, height=size)))
    for name, text in (("ic_launcher_foreground.xml", vector()), ("ic_launcher_monochrome.xml", vector(True))):
        with open(os.path.join(RES, name), "w") as f:
            f.write(text)
