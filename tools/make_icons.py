#!/usr/bin/env python3
"""Draws the icons of the game program and the launcher (platform/windows/*.ico).

    uv run --with playwright --with pillow python -I tools/make_icons.py [--show DIR]

Two shards of ice stand as the "II" in front of a bronze ring: with a burning
sky in it for the launcher, a cold one for the game. The picture is made of the
shapes described below, nothing else goes in; a browser (Playwright's Chromium)
turns them into pixels. The sizes up to 32 have a drawing of their own with
fewer and thicker shapes. The launcher's window icon outside Windows
(launcher/app/art/icon.png) comes from here too. --show also writes each size
as a PNG into DIR.
"""

import argparse
import io
import math
import os
import random
import struct

from PIL import Image
from playwright.sync_api import sync_playwright

SIZES = (16, 20, 24, 32, 40, 48, 64, 128, 256)
SMALL = 32
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "platform", "windows")


def shard(cx,top,bot,w,tilt,small):
    h=w/2; sh=top+w*1.15; fo=bot-w*1.0; r=cx-w*.08  # r: ridge
    L,R=cx-h,cx+h
    p=lambda *a:' '.join(f'{x:.1f},{y:.1f}' for x,y in a)
    lt,rt=(cx-w*.02,top),(cx+w*.05,bot)
    g=f'<g transform="rotate({tilt} {cx} 256)">'
    out=p(lt,(R,sh+w*.12),(R,fo),rt,(L,fo-w*.2),(L,sh))
    g+=f'<polygon points="{out}" fill="#06131c" stroke="#06131c" stroke-width="{30 if small else 17}" stroke-linejoin="round"/>'
    g+=f'<polygon points="{p(lt,(r,sh+w*.42),(r,fo+w*.06),rt,(L,fo-w*.2),(L,sh))}" fill="url(#iceL)"/>'
    g+=f'<polygon points="{p(lt,(R,sh+w*.12),(R,fo),rt,(r,fo+w*.06),(r,sh+w*.42))}" fill="url(#iceR)"/>'
    g+=f'<polygon points="{p(lt,(r,sh+w*.42),(L,sh))}" fill="#fbffff"/>'
    g+=f'<polygon points="{p(lt,(R,sh+w*.12),(r,sh+w*.42))}" fill="#7cc6e6"/>'
    if not small:
        g+=f'<polygon points="{p((L,fo-w*.2),(r,fo+w*.06),rt)}" fill="#8fd3ee"/>'
        g+=f'<polygon points="{p((R,fo),(r,fo+w*.06),rt)}" fill="#0f4569"/>'
        # inner cracks of light
        g+=f'<polygon points="{p((L+w*.10,sh+w*.7),(L+w*.24,sh+w*.95),(L+w*.17,sh+w*2.0),(L+w*.08,sh+w*1.5))}" fill="#fff" opacity=".75"/>'
        g+=f'<polygon points="{p((r+w*.16,sh+w*1.5),(R-w*.08,sh+w*1.1),(R-w*.10,sh+w*2.1),(r+w*.2,sh+w*2.7))}" fill="#bff0ff" opacity=".28"/>'
        rnd=random.Random(int(cx)); H=fo-sh
        for i in range(7):  # facets of light and dark, as in broken ice
            y0=sh+w*.6+H*.78*i/7; d=rnd.uniform(.10,.2)*H
            g+=f'<polygon points="{p((L,y0),(r,y0+d*.7),(r,y0+d*1.3),(L,y0+d*.5))}" fill="{"#fff" if i%2 else "#4aa3cf"}" opacity="{rnd.uniform(.12,.34):.2f}"/>'
            g+=f'<polygon points="{p((r,y0+d*.7),(R,y0-d*.1),(R,y0+d*.55),(r,y0+d*1.4))}" fill="{"#9fe4ff" if i%2 else "#0b3c5e"}" opacity="{rnd.uniform(.14,.36):.2f}"/>'
        g+=f'<polyline points="{p(lt,(r,sh+w*.42),(r,fo+w*.06),rt)}" fill="none" stroke="#fff" stroke-width="3" opacity=".9"/>'
    return g+'</g>'
def mini(x,y,w,h,t):
    # a small crystal that grows from (x,y)
    p=lambda *a:' '.join(f'{x+u:.1f},{y+v:.1f}' for u,v in a); a=w/2
    return (f'<g transform="rotate({t} {x} {y})"><polygon points="{p((-a*.1,-h),(a,-h+w*.8),(a*.8,-w*.5),(a*.1,0),(-a*.8,-w*.6),(-a,-h+w*.7))}" fill="url(#iceR)" stroke="#06131c" stroke-width="9" stroke-linejoin="round"/>'
        f'<polygon points="{p((-a*.1,-h),(a*.1,-h+w*1.05),(a*.1,0),(-a*.8,-w*.6),(-a,-h+w*.7))}" fill="url(#iceL)"/><polygon points="{p((-a*.1,-h),(a*.1,-h+w*1.05),(-a,-h+w*.7))}" fill="#fbffff"/>'
        f'<polygon points="{p((-a*.1,-h),(a,-h+w*.8),(a*.1,-h+w*1.05))}" fill="#7cc6e6"/></g>')
def svg(kind,small):
    sky=('#ffd27a','#f0692a','#8c1f1c','#2a0d14') if kind=='launcher' else ('#e9fbff','#4fb3d6','#17527a','#081c30')
    R=196; cy=258
    s=f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512"><defs>
<radialGradient id="sky" cx=".5" cy=".62" r=".62"><stop offset="0" stop-color="{sky[0]}"/><stop offset=".3" stop-color="{sky[1]}"/><stop offset=".68" stop-color="{sky[2]}"/><stop offset="1" stop-color="{sky[3]}"/></radialGradient>
<linearGradient id="iceL" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f2fdff"/><stop offset=".5" stop-color="#b4e6f7"/><stop offset="1" stop-color="#5fb2d8"/></linearGradient>
<linearGradient id="iceR" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#58aed6"/><stop offset=".55" stop-color="#2a7daf"/><stop offset="1" stop-color="#155781"/></linearGradient>
<linearGradient id="br" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#ffe9ae"/><stop offset=".35" stop-color="#cf9a48"/><stop offset=".62" stop-color="#7c5222"/><stop offset="1" stop-color="#e0b264"/></linearGradient>
<linearGradient id="br2" x1="1" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#ffe4a0"/><stop offset=".5" stop-color="#7a5021"/><stop offset="1" stop-color="#4a2f14"/></linearGradient>
<filter id="soft"><feGaussianBlur stdDeviation="5"/></filter><filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="15"/></filter><clipPath id="disc"><circle cx="256" cy="{cy}" r="{R}"/></clipPath></defs>
<circle cx="256" cy="{cy}" r="{R+30}" fill="#0b0a09"/><circle cx="256" cy="{cy}" r="{R}" fill="url(#sky)"/>'''
    if not small:
        hot='#ffb45a' if kind=='launcher' else '#c9f3ff'; dark='#4a1016' if kind=='launcher' else '#0a2c48'
        s+=f'<g clip-path="url(#disc)" filter="url(#soft)"><path d="M40 190 Q150 150 250 178 T480 130 L480 150 Q380 176 280 200 T40 214Z" fill="{hot}" opacity=".55"/><path d="M40 120 Q170 84 300 118 T480 84 L480 112 Q360 138 260 140 T40 160Z" fill="{dark}" opacity=".75"/><path d="M40 238 Q180 214 300 236 T480 206 L480 216 Q380 246 280 250 T40 254Z" fill="{hot}" opacity=".5"/></g>'
        s+=f'<g clip-path="url(#disc)"><path d="M40 392 L112 322 L146 350 L206 286 L256 344 L318 272 L366 334 L404 300 L480 380 V480 H40Z" fill="#1a0b10" opacity=".55"/><path d="M40 430 L130 372 L190 404 L262 356 L340 402 L408 362 L480 420 V480 H40Z" fill="#0c0709"/></g>'.replace('#1a0b10','#1a0b10' if kind=='launcher' else '#0a2540').replace('#0c0709','#0c0709' if kind=='launcher' else '#06131f')
    w=30 if not small else 40
    s+=f'<circle cx="256" cy="{cy}" r="{R+w/2-4}" fill="none" stroke="url(#br)" stroke-width="{w}"/>'
    if not small:
        s+=f'<circle cx="256" cy="{cy}" r="{R}" fill="none" stroke="url(#br2)" stroke-width="7"/><circle cx="256" cy="{cy}" r="{R+27}" fill="none" stroke="#2c1a0a" stroke-width="4"/>'
        for a in range(8):  # rivets and engraved lines of the ring
            t=math.radians(a*45+22.5); x,y=256+(R+12)*math.cos(t),cy+(R+12)*math.sin(t)
            s+=f'<circle cx="{x:.1f}" cy="{y:.1f}" r="8.5" fill="#3b230c"/><circle cx="{x-1:.1f}" cy="{y-1.4:.1f}" r="6" fill="url(#br)"/>'
        s+=f'<circle cx="256" cy="{cy}" r="{R+21}" fill="none" stroke="#ffeec0" stroke-width="2" opacity=".6"/>'
        s+=f'<g filter="url(#glow)" opacity=".6"><rect x="142" y="90" width="76" height="330" rx="38" fill="#a8ecff"/><rect x="294" y="90" width="76" height="330" rx="38" fill="#a8ecff"/></g>'
        s+=mini(112,462,42,136,-22)+mini(402,466,42,142,22)
        s+=shard(180,10,486,88,0,0)+shard(332,22,498,88,0,0)
        s+=mini(138,496,34,96,-12)+mini(256,500,38,112,2)+mini(376,500,36,102,13)
    else: s+=shard(174,14,498,112,0,1)+shard(338,14,498,112,0,1)
    return s+'</svg>'

def pixels(browser, drawing):
    page = browser.new_page(viewport={"width": 512, "height": 512}, device_scale_factor=2)
    page.set_content("<style>*{margin:0;background:transparent}</style>" + drawing)
    picture = Image.open(io.BytesIO(page.screenshot(omit_background=True))).convert("RGBA")
    page.close()
    return picture


def png(picture):
    out = io.BytesIO()
    picture.save(out, "PNG", optimize=True)
    return out.getvalue()


def rows_of(picture):
    data, width = picture.tobytes(), picture.width * 4
    return [data[i : i + width] for i in range(0, len(data), width)]


def bitmap(rows):
    """The older form of an icon's picture: BGRA from the bottom up, then an
    empty mask (the alpha channel says what is seen)."""
    size = len(rows)
    data = b"".join(bytes(row[i + j] for i in range(0, len(row), 4) for j in (2, 1, 0, 3)) for row in reversed(rows))
    mask = bytes((size + 31) // 32 * 4 * size)
    return struct.pack("<IiiHHIIiiII", 40, size, size * 2, 1, 32, 0, len(data) + len(mask), 0, 0, 0, 0) + data + mask


def icon(pictures):
    """pictures: (size, bytes). Windows reads PNGs only for the large ones
    everywhere."""
    at = 6 + 16 * len(pictures)
    head, body = struct.pack("<HHH", 0, 1, len(pictures)), b""
    for size, data in pictures:
        head += struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32, len(data), at + len(body))
        body += data
    return head + body


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--show", metavar="DIR", help="also write every size as a PNG into DIR")
    parser.add_argument("--browser", metavar="FILE", help="the browser to draw with, instead of Playwright's own")
    given = parser.parse_args()
    with sync_playwright() as play:
        browser = play.chromium.launch(executable_path=given.browser)
        for kind, name in (("game", "iwd2r"), ("launcher", "iwd2r-launcher")):
            large, small = pixels(browser, svg(kind, 0)), pixels(browser, svg(kind, 1))
            drawn = [(size, (small if size <= SMALL else large).resize((size, size), Image.LANCZOS)) for size in SIZES]
            with open(os.path.join(OUT, name + ".ico"), "wb") as out:
                out.write(icon([(size, png(one) if size >= 128 else bitmap(rows_of(one))) for size, one in drawn]))
            if kind == "launcher":
                dict(drawn)[128].save(os.path.join(ROOT, "launcher", "app", "art", "icon.png"), optimize=True)
            if given.show:
                os.makedirs(given.show, exist_ok=True)
                for size, one in drawn:
                    one.save(os.path.join(given.show, f"{name}-{size}.png"))
        browser.close()


if __name__ == "__main__":
    main()
