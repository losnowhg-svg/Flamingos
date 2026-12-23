"""4.0: the two special table styles, "Camino" and "Condominio", filled in by themselves.

They were drawn for Christmas 2026 and now follow the season: tree, lights and BUON NATALE from 8 December to
6 January, plain snow in winter, flowers and petals from March. Rows, zones and our place come from the Classifica.
Scenes are painted on cells of 4 px, lights are summed, then the CRT finish (as in the scripts they come from).
"""
from __future__ import annotations

import datetime as dt
import functools
import io
import math
import random
import re
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from pixel_fonts import pixel_text_runs

ROOT = Path(__file__).resolve().parent
STYLES = {'schermo': 'Schermo', 'camino': 'Camino', 'condominio': 'Condominio'}
SEASONS = ('natale', 'inverno', 'primavera')
FORMATS = ('Post 4:5', 'Story 9:16')
W, C, GW = 1080, 4, 270
PINK, HOT, DPINK = (255, 92, 176), (255, 40, 140), (150, 20, 90)
INK, WHITE, CREAM = (14, 8, 24), (250, 246, 255), (255, 240, 214)
GOLD, LGOLD, DGOLD = (255, 206, 84), (255, 236, 160), (176, 112, 34)
RED, DRED, GREEN, DGREEN = (214, 34, 48), (138, 14, 38), (40, 150, 80), (14, 78, 54)
MINT, AZURE = (92, 240, 150), (92, 200, 255)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16


def _grow(a, size):
    """Dilate a mask (bool or 0/1/255) with a size x size square."""
    a = np.asarray(a); m = Image.fromarray(((a > 0)*255).astype(np.uint8))
    return np.asarray(m.filter(ImageFilter.MaxFilter(size)))


def _blur(a, sigma):
    """Gaussian blur of a float array (rows x columns[ x 3]) with NumPy only."""
    r = max(1, int(round(3*sigma))); k = np.exp(-np.arange(-r, r+1, dtype=np.float32)**2/(2*sigma*sigma)); k /= k.sum()
    a = a.astype(np.float32)
    for axis in (0, 1):
        pad = [(0, 0)]*a.ndim; pad[axis] = (r, r); q = np.pad(a, pad, mode='reflect'); out = np.zeros_like(a); n = a.shape[axis]
        for i, w in enumerate(k):
            out += w*(q[i:i+n] if axis == 0 else q[:, i:i+n])
        a = out
    return a


def _enlarge(a, size):
    """Smooth enlargement of a float array to (width, height)."""
    if a.ndim == 2:
        return np.asarray(Image.fromarray(a.astype(np.float32), 'F').resize(size, Image.Resampling.BILINEAR))
    return np.dstack([_enlarge(a[..., i], size) for i in range(a.shape[2])])


def _soft(a, sigma):
    """A wide blur of a full-size array, made at a quarter of the size."""
    h, w = a.shape[:2]; H4, W4 = math.ceil(h/4), math.ceil(w/4)
    pad = [(0, H4*4-h), (0, W4*4-w)]+[(0, 0)]*(a.ndim-2); q = np.pad(a, pad, mode='edge')
    q = q.reshape(H4, 4, W4, 4, *a.shape[2:]).mean((1, 3))
    return _enlarge(_blur(q, sigma/4), (W4*4, H4*4))[:h, :w]


def _kit(story, season):
    """The drawing tools of one poster: its arrays of cells, its lights and the functions that paint on them."""
    H = 1920 if story else 1350
    GH = math.ceil(H/4)
    # what lies on roofs and sills: snow, or leaves from March
    SNOW, SNOW2, SNOW3 = ((250, 251, 255), (204, 216, 246), (150, 166, 216)) if season != 'primavera' else \
        ((126, 206, 104), (74, 160, 82), (44, 112, 76))
    gy, gx = np.mgrid[0:GH, 0:GW]
    B4 = BAYER[gy % 4, gx % 4]
    low = np.zeros((GH, GW, 3), np.float32); light = np.zeros_like(low); light2 = np.zeros_like(low)
    keepm = np.zeros((GH, GW), bool)

    def rect(x0, y0, x1, y1, c, dst=None):
        dst = low if dst is None else dst
        dst[max(0, int(y0)):max(0, int(y1)+1), max(0, int(x0)):max(0, int(x1)+1)] = c
    def dot(x, y, c, dst=None):
        dst = low if dst is None else dst
        if 0 <= x < GW and 0 <= y < GH: dst[int(y), int(x)] = c
    def frame(x0, y0, x1, y1, c, w=1):
        rect(x0, y0, x1, y0+w-1, c); rect(x0, y1-w+1, x1, y1, c); rect(x0, y0, x0+w-1, y1, c); rect(x1-w+1, y0, x1, y1, c)
    def glowbox(x0, y0, x1, y1, c, wide=False): 
        d = light2 if wide else light
        x0, y0, x1, y1 = (max(0, int(v)) for v in (x0, y0, x1, y1)); d[y0:y1+1, x0:x1+1] = np.maximum(d[y0:y1+1, x0:x1+1], np.array(c, np.float32))
    def ramp(t, stops, bands=14):
        f = np.clip(t, 0, 1)*bands; f = (np.floor(f)+(B4 < (f % 1)))/bands
        return np.stack([np.interp(f, [s[0] for s in stops], [s[1][i] for s in stops]) for i in range(3)], -1)
    def sprite(rows, x, y, pal):
        for j, row in enumerate(rows):
            for i, ch in enumerate(row):
                if ch in pal: dot(x+i, y+j, pal[ch])

    def bulb(x, y, c, p=1.):
        c = np.array(c, np.float32)
        rect(x, y, x+1, y+1, c*.85); dot(x, y, np.minimum(255, c+70)); glowbox(x-1, y-1, x+2, y+2, c*.6*p)
    def garland(x0, x1, y, cols, sag=3, span=30, step=6, green=True, seed=1):
        r = random.Random(seed)
        for x in range(x0, x1+1):
            yy = y+round(sag*math.sin(math.pi*((x-x0) % span)/span))
            if green:
                for dy in range(-1, 3): dot(x, yy+dy, r.choice(((22, 96, 60), (30, 124, 70), (14, 70, 50))))
                if r.random() < .3: dot(x, yy+3, (22, 96, 60))
                if r.random() < .25: dot(x, yy-2, (30, 124, 70))
            else: dot(x, yy, (22, 48, 34))
        for k, x in enumerate(range(x0+3, x1-1, step)):
            bulb(x, y+round(sag*math.sin(math.pi*((x-x0) % span)/span))+(0 if green else 1), cols[k % len(cols)])

    def fir(cx, base, h, lit=True, seed=1, dark=0.):
        r = random.Random(seed); q = 1-dark
        rect(cx-1, base-3, cx+1, base, np.array((92, 54, 34))*q)
        tiers = max(3, h//9)
        for k in range(h-3):
            y = base-3-k; t = k/(h-3); tier = (k % (h/tiers))/(h/tiers); w = (1-t)*h*.34*(1.12-.42*tier)
            for x in range(int(cx-w), int(cx+w)+1):
                u = (x-cx)/max(1, w); c = np.array((28, 110, 70) if u < -.1 else (18, 82, 60) if u < .5 else (12, 58, 52), np.float32)*q
                if BAYER[y % 4, x % 4] < .25: c = c*.8
                dot(x, y, c)
            if tier < .2:
                for x in range(int(cx-w), int(cx+w)+1):
                    if r.random() < .62: dot(x, y, np.array(SNOW if x < cx+w*.4 else SNOW2)*q)
        if lit:
            cols = [RED, GOLD, PINK, AZURE, (255, 140, 60)]; n = 0
            for k in range(4, h-8, 4):
                w = (1-k/(h-3))*h*.28
                for x in range(int(cx-w), int(cx+w)+1, 4):
                    yy = base-3-k+round((x-cx)*.18); c = np.array(cols[n % 5], np.float32); n += 1
                    rect(x, yy, x+1, yy+1, np.clip(c+30, 0, 255)); rect(x, yy, x+1, yy+1, c*.55, light)
            star(cx, base-h)
    STAR = ((0, -3), (0, -2), (-1, -1), (0, -1), (1, -1), (-3, 0), (-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (3, 0), (-1, 1), (0, 1), (1, 1), (-2, 2), (-1, 2), (1, 2), (2, 2))
    def star(cx, top):
        for dx, dy in STAR: dot(cx+dx, top+dy, (255, 236, 130))
        glowbox(cx-3, top-3, cx+3, top+2, (170, 120, 30)); glowbox(cx-4, top-4, cx+4, top+4, (90, 60, 10), True)

    SPR_FL = ["..##.......", ".#.##......", "...##....##", "..##...###.", ".##..####..", ".########..", "..######...", "...####....", "....#......", "...#......."]
    SLEIGH = ["..........R..", "..WW.....RRR.", ".BBBB....WWW.", "BBBBBB...SRR.", "BBBBBBB.RRRRR", "GRRRRRRRRRRRG", ".GRRRRRRRRRG.", "..RRRRRRRRR..", "..G......G...", "GGGGGGGGGGGGG"]
    def sleigh(sx, sy, n=2):
        sprite(SLEIGH, sx, sy, {'R': (166, 12, 40), 'W': (110, 60, 84), 'B': (84, 36, 30), 'S': (84, 40, 50), 'G': (120, 70, 20)})
        for i in range(n):
            sprite(SPR_FL, sx-15-i*13, sy-3-i*3, {'#': (206, 10, 100)})
            for k in range(4): dot(sx-15-i*13+10+k, sy+3-i*3, (120, 70, 30))

    HAT = ["......RRRR...", "....RRRRRRR..", "...RRRRRRRRr.", ".WWRRRRRRRRr.", "WWWWr.RRRRRRr", "WWWW..RRRRRRr", ".WW..WWWWWWWW", ".....wWWWWWWw"]
    FM = Image.open(ROOT/'assets'/'boss'/'flamingo.png').convert('L')
    SIL = np.zeros((GH, GW), bool)
    def flamingo(fx, fy, h, mirror=False, scarf=True, hat=False, legs=True, glow=(120, 8, 66), sticker=False, hatk=None):
        """Our flamingo, top-left cell and height; mirror: facing right. Returns the head (x, y) and the size."""
        fw = round(FM.width*h/FM.height)
        a = np.asarray(FM.resize((fw, h), Image.Resampling.BOX)) > 110
        ex, ey = round(116/706*fw), round(45/900*h)                   # the middle of the head (assets/boss/bosses.json)
        crown = np.nonzero(a[:, max(0, ex-1):ex+2].any(1))[0].min()
        X = (lambda x: fx+fw-1-x) if mirror else (lambda x: fx+x)
        sil = np.zeros((GH, GW), bool); ys, xs = np.nonzero(a)
        for y, x in zip(ys, xs):
            if not legs and y > h*.6 : continue
            if 0 <= X(x) < GW and 0 <= y+fy < GH: sil[y+fy, X(x)] = True
        edge = (_grow(sil, 3) > 0) & ~sil; low[edge] = (96, 0, 62)
        if sticker:
            o2 = (_grow(edge, 3) > 0) & ~edge & ~sil; low[o2] = WHITE; SIL[o2] = True
        rel = (gy-fy)/h; relx = (gx-fx)/fw; relx = 1-relx if mirror else relx
        tone = rel*1.1+relx*.35-.1+(B4-.5)*.12
        body = np.where((tone > .62)[..., None], np.array((226, 24, 122)), np.where((tone > .34)[..., None], np.array((255, 70, 160)), np.array((255, 132, 196))))
        low[sil] = body[sil]; low[sil & ~np.roll(sil, 1, 0)] = (255, 186, 222); low[sil & (gy > fy+.62*h)] = (255, 150, 206)
        light2[sil] = np.maximum(light2[sil], np.array(glow, np.float32)); SIL[sil] = True; SIL[edge] = True
        d = 1 if mirror else -1
        e = X(ex); dot(e, ey+fy, WHITE); dot(e, ey+fy-1, WHITE); dot(e+d, ey+fy, INK); dot(e+d, ey+fy-1, INK)
        for y, x in zip(ys, xs):
            if h*.115 < y < h*.2 and x < fw*.09: dot(X(x), y+fy, (255, 236, 214))
        if scarf:
            nk = round(h*.235)
            for j in range(max(3, h//14)):
                r_ = np.nonzero(a[nk+j])[0]; p, q = r_.min()-1, min(r_.max(), r_.min()+round(h*.12))+1
                for x in range(p, q+1): dot(X(x), nk+j+fy, WHITE if ((x-p)//2) % 2 else (24, 150, 84))
            for t in range(round(h*.17)):
                yy = nk+1+round(1.6*math.sin(t*.7))+t//4
                for j in range(max(3, h//17)): dot(X(q+1+t), yy+j+fy, WHITE if (t//2) % 2 else (24, 150, 84))
        if hat:
            hr = HAT if mirror else [r[::-1] for r in HAT]; hx = X(ex)-(8 if mirror else len(HAT[0])-9)+1; hy = crown+fy-len(HAT)+2
            m = np.zeros((GH, GW), np.uint8)
            for j, row in enumerate(hr):
                for i, ch in enumerate(row):
                    if ch != '.' and 0 <= hx+i < GW and hy+j >= 0: m[hy+j, hx+i] = 1
            low[(_grow(m, 3) > 0) & (m == 0)] = INK; SIL[_grow(m, 3) > 0] = True
            sprite(hr, hx, hy, {'R': RED, 'r': DRED, 'W': SNOW, 'w': SNOW2})
        return X(ex), ey+fy, fw

    im = None
    def blurred(a, s): return _enlarge(_blur(a, s), (GW*C, GH*C))[:H, :W]
    def screen(a, b): return 255-(255-a)*(255-np.clip(b, 0, 255))/255
    def big(m): return np.repeat(np.repeat(m, C, 0), C, 1)[:H, :W]
    def expose(gain=1., keep=None, own=.7):
        """low + lights -> the full-size image. keep: cells that show their own colour through the glow."""
        nonlocal im
        img = big(low).clip(0, 255); crisp = img.copy()
        for a, s, k in ((light, 1.6, .75), (light, 5, .85), (light2, 7, 1), (light2, 18, 1)): img = screen(img, blurred(a, s)*k*gain)
        keep = big((light.max(2) > 88) | keepm if keep is None else keep)[..., None]; img = np.where(keep, img*(1-own)+crisp*own, img)
        im = Image.fromarray(img.clip(0, 255).astype(np.uint8)).convert('RGBA'); return im
    def text(t, color, size, bold=0, style='CRT Terminal', width=None):
        a = pixel_text_runs([(t.replace('0', 'O') if style == 'CRT Terminal' else t, color)], style, size, width)
        if not bold: return a
        o = Image.new('RGBA', (a.width+bold, a.height)); o.alpha_composite(a, (0, 0)); o.alpha_composite(a, (bold, 0)); return o
    def stroke(a, px, color=INK):
        al = np.pad(np.asarray(a.getchannel('A')), px); g = _grow(al, 2*px+1)
        o = np.zeros((*al.shape, 4), np.uint8); o[g > 0] = (*color, 255); o = Image.fromarray(o); o.alpha_composite(a, (px, px)); return o
    def put(a, x, y, anchor='c', shadow=None, off=4):
        px = round(x-a.width/2) if anchor == 'c' else round(x) if anchor == 'l' else round(x-a.width); py = round(y-a.height/2)
        if shadow:
            s = Image.new('RGBA', a.size, (*shadow, 255)); s.putalpha(a.getchannel('A')); im.alpha_composite(s, (px+off, py+off))
        im.alpha_composite(a, (px, py)); return px, py, px+a.width, py+a.height
    def glow(a, x, y, color, sig, k=1):
        lay = np.zeros((H, W), np.float32); px, py = round(x-a.width/2), round(y-a.height/2); al = np.asarray(a.getchannel('A'), np.float32)/255
        X0, Y0 = max(0, px), max(0, py); lay[Y0:py+a.height, X0:px+a.width] = al[Y0-py:, X0-px:][:H-Y0, :W-X0]
        g = _soft(lay, sig)[..., None]*np.array(color, np.float32)*k
        im.paste(Image.fromarray(screen(np.asarray(im.convert('RGB'), np.float32), g).clip(0, 255).astype(np.uint8)))
    def snowcap(a, seed=3, top=.35):
        """Snow on the upward edges of a lettering image (RGBA)."""
        al = np.asarray(a.getchannel('A')) > 0; o = Image.new('RGBA', (a.width, a.height+12)); o.alpha_composite(a, (0, 12)); d = ImageDraw.Draw(o); r = random.Random(seed)
        for x in range(0, a.width-C+1, C):
            col = al[:, x+1]
            for y in range(len(col)):
                if col[y] and (y == 0 or not col[y-1]):
                    first = y < a.height*top; h = r.choice((8, 8, 12)) if first else 4
                    d.rectangle((x, 12+y-h+4, x+C-1, 12+y+3), fill=(*SNOW, 255))
                    if first and r.random() < .35: d.rectangle((x, 16+y, x+C-1, 19+y+r.choice((0, 4))), fill=(*SNOW2, 255))
        return o
    def sign(t, size, body, body2, rim, dark, width=None, style='CRT Scoreboard', r1=5, r2=13):
        """Chunky lettering: two-tone body, coloured rim, dark outline."""
        a = np.asarray(text(t, WHITE, size, 0, style, width).getchannel('A')); b = np.pad(a, 14)
        tube = _grow(b, r2); o = np.zeros((*b.shape, 4), np.uint8)
        o[_grow(tube, 9) > 0] = (*dark, 255); o[tube > 0] = (*rim, 255)
        inner = _grow(b, r1) > 0; yy = np.arange(b.shape[0])[:, None]*np.ones(b.shape, int)
        o[inner] = (*body, 255); o[inner & (yy > b.shape[0]*.58)] = (*body2, 255); return Image.fromarray(o)
    def snowfall(n, safe=None, seed=77):
        r = random.Random(seed); fl = np.zeros((GH, GW), np.float32); s = (_grow(SIL, 3) > 0)
        if safe is not None: s |= safe
        for _ in range(n):
            x, y = r.randrange(1, GW-1), r.randrange(1, GH-1)
            if s[y, x]: continue
            if r.random() < .22: fl[y:y+2, x:x+2] = .95
            else: fl[y, x] = r.choice((.45, .7, .9))
        return big(fl)[..., None]
    def finish(q=None, vig=.26, falling=SNOW, bloom=.3):
        a = np.asarray(im.convert('RGB')).astype(np.float32)
        if q is not None: a = a*(1-q)+np.array(falling, np.float32)*q
        a = screen(a, _soft(np.clip(a-150, 0, 255), 9)*bloom)
        a[::4] *= .9; a[1::4] *= .96
        yy = ((np.arange(H, dtype=np.float32)-H/2)/(H/2))**2; xx = ((np.arange(W, dtype=np.float32)-W/2)/(W/2))**2
        a *= (1-vig*(xx[None]+yy[:, None])/2)[..., None]
        a[..., 0] = np.roll(a[..., 0], 1, 1); a[..., 2] = np.roll(a[..., 2], -1, 1)
        return Image.fromarray(a.clip(0, 255).astype(np.uint8))
    return SimpleNamespace(**locals())


def _camino(rows, ours, zones, words, story, season):
    """The table on a parchment hanging over the lit fireplace, our flamingo on the mantel."""
    g = _kit(story, season)
    (rect, dot, glowbox, ramp, sprite, garland, bulb, fir, flamingo, expose, text, put, glow, sign, finish, light2, low, keepm, GH, H, B4,
     gx, gy, SNOW, SNOW2) = (g.rect, g.dot, g.glowbox, g.ramp, g.sprite, g.garland, g.bulb, g.fir, g.flamingo, g.expose, g.text, g.put,
                             g.glow, g.sign, g.finish, g.light2, g.low, g.keepm, g.GH, g.H, g.B4, g.gx, g.gy, g.SNOW, g.SNOW2)
    xmas, spring, n_ = season == 'natale', season == 'primavera', len(rows)
    MY = 359 if story else 274                                   # the mantel
    FB = MY+80 if story else GH                                  # the hearth floor
    # log wall
    LOG = 13
    for y in range(GH):
        k = y % LOG; row = y//LOG
        sh = [.5, .78, 1.0, 1.14, 1.16, 1.1, 1.04, .98, .92, .86, .78, .68, .56][k]
        for x in range(GW):
            g_ = math.sin(x*.05+row*2.3+.5*math.sin(x*.13+k*.7))*.5+math.sin(x*.21+k*1.3+row)*.25
            low[y, x] = np.array((112, 62, 38) if row % 2 else (102, 55, 36))*sh*(1+.10*np.sign(g_)*(abs(g_) > .42))
    r = random.Random(5)
    for _ in range(16):                                                                      # knots
        x, row = r.randrange(6, GW-6), r.randrange(0, GH//LOG-5); y = row*LOG+6; rect(x-2, y-1, x+2, y+1, (74, 38, 26)); rect(x-1, y, x+1, y, (52, 26, 20))
    low *= np.clip(.62+.5*np.minimum(1, gy/MY*.82), 0, 1)[..., None]
    # window on the snowy night
    WX0, WX1 = 228, 262
    WY0, WY1 = (222, 270) if story else (156, 196)
    rect(WX0-4, WY0-4, WX1+4, WY1+4, (64, 32, 24)); rect(WX0-3, WY0-3, WX1+3, WY1+3, (150, 92, 54)); rect(WX0-1, WY0-1, WX1+1, WY1+1, (64, 32, 24))
    z = np.zeros((GH, GW), bool); z[WY0:WY1+1, WX0:WX1+1] = True
    sky = ramp((gy-WY0)/(WY1-WY0), [(0, (14, 16, 60)), (1, (74, 60, 142))], 8); low[z] = sky[z]
    mm = z & ((gx-254)**2+(gy-WY0-9)**2 <= 26); low[mm] = (255, 240, 206); glowbox(249, WY0+4, 259, WY0+14, (60, 50, 44), True)
    for x in range(WX0, WX1+1):
        h = int(16+4*math.sin(x*.16)); rect(x, WY1-h, x, WY1, (120, 134, 200) if not spring else (66, 104, 110))
        h = int(9+3*math.sin(x*.21+2)); rect(x, WY1-h, x, WY1, (222, 230, 252) if not spring else (74, 150, 92))
    fir(236, WY1-4, 20, lit=False, seed=3); fir(256, WY1-3, 15, lit=False, seed=5)
    if not spring:
        for _ in range(46): x, y = r.randrange(WX0, WX1), r.randrange(WY0, WY1); dot(x, y, SNOW)
    WM = (WY0+WY1)//2; rect(244, WY0, 245, WY1, (150, 92, 54)); rect(WX0, WM, WX1, WM+1, (150, 92, 54)); rect(246, WY0, 246, WY1, (64, 32, 24)); rect(WX0, WM+2, WX1, WM+2, (64, 32, 24))
    for x0, x1 in ((WX0, 243), (247, WX1)):
        for x in range(x0, x1+1):
            for yb in (WM-1, WY1): d_ = min(x-x0, x1-x); h = max(0, 4-d_)+1; rect(x, yb-h, x, yb, SNOW)
    rect(WX0-6, WY1+4, WX1+5, WY1+6, (150, 92, 54)); rect(WX0-6, WY1+7, WX1+5, WY1+7, (64, 32, 24))
    # garland along the top
    if xmas: garland(0, GW-1, 2, [RED, GOLD, PINK, AZURE, (255, 150, 60)], 5, 54, 7, True, 5)
    if story and xmas:
        rr = random.Random(8); WCX, WCY = 135, 38
        for _ in range(2600):
            a_ = rr.random()*6.283; q_ = 17+rr.gauss(0, 2.3); dot(int(WCX+q_*math.cos(a_)), int(WCY+q_*math.sin(a_)), rr.choice(((22, 96, 60), (30, 124, 70), (14, 70, 50), (46, 146, 84))))
        for k in range(12):
            a_ = k*6.283/12+.2; bulb(int(WCX+17*math.cos(a_)), int(WCY+17*math.sin(a_)), (GOLD, RED, PINK, AZURE)[k % 4])
        sprite(['RRRR...RRRR', 'RrRRR.RRRrR', 'RRRRRRRRRRR', '.RRRrrrRRR.', '...RrrrR...', '..RRR.RRR..', '..RR...RR..', '.RRR...RRR.', '.RR.....RR.'], WCX-5, WCY+13, {'R': RED, 'r': DRED})
    # ---- the parchment
    SX0, SX1 = 8, 212
    SY0, SY1 = (112, 352) if story else (57, 267)
    rng = np.random.default_rng(3); jag = [round(1.1*math.sin(y*.5)+rng.random()*1.4-.4) for y in range(GH)]
    rect(SX0+4, SY0+4, SX1+5, SY1+4, (40, 20, 18))
    for y in range(SY0, SY1+1):
        a, b = SX0+2+jag[y], SX1-2-jag[(y*7+3) % GH]
        for x in range(a, b+1):
            e = min(x-a, b-x); n = math.sin(x*.11+y*.07)+math.sin(x*.05-y*.13+2)
            c = np.array((250, 230, 188) if n+(BAYER[y % 4, x % 4]-.5)*.8 > -.55 else (242, 216, 168))
            if e < 2: c = np.array((206, 160, 106))
            elif e < 5 and BAYER[y % 4, x % 4] < .5: c = np.array((228, 192, 138))
            low[y, x] = c
    def roll(y0, x0, x1, up):
        prof = [(196, 150, 96), (232, 196, 140), (252, 234, 194), (255, 244, 212), (244, 218, 170), (222, 180, 124), (180, 132, 82), (128, 84, 54)]
        for k, c in enumerate(prof): rect(x0, y0+k, x1, y0+k, c)
        for x, s in ((x0, -1), (x1, 1)):
            rect(x-4 if s < 0 else x, y0-1, x if s < 0 else x+4, y0+8, (92, 46, 28)); rect(x-3 if s < 0 else x+1, y0, x-1 if s < 0 else x+3, y0+3, (164, 98, 54))
            rect(x-6 if s < 0 else x+5, y0+2, x-5 if s < 0 else x+6, y0+5, GOLD)
        rect(x0+2, y0+8, x1-2, y0+8, (170, 124, 80))
    roll(SY0-5, SX0, SX1, True); roll(SY1-4, SX0, SX1, False)
    RY, RH = (133, 213.2/n_) if story else (77, 186.55/n_)                               # thirteen rows as drawn, any number fits
    hr = min(20, int(RH))
    ZC = dict(promo=((206, 232, 176), (30, 150, 84), (10, 92, 50)), playoff=((190, 220, 244), (36, 122, 214), (14, 66, 142)))
    rows_y = [RY+i*RH for i in range(n_)]
    for i, y in enumerate(rows_y):
        y = round(y); zone = ZC.get(zones[i])
        m = np.zeros((GH, GW), bool); m[y:y+hr, SX0+5:SX1-4] = True
        if zone:                                                                         # promotion green, play-off blue
            low[m] = np.array(zone[0])*(low[m]/np.array((250, 230, 188)))**.8
            rect(SX0+5, y, SX0+18, y+hr-1, zone[1]); rect(SX0+5, y, SX0+18, y, np.minimum(255, np.array(zone[1])+50)); rect(SX0+5, y+hr-1, SX0+18, y+hr-1, zone[2])
        elif i % 2 == 0 and i != ours: low[m] = low[m]*.94
        if i:
            for x in range(SX0+8, SX1-7, 3): dot(x, y-1, (196, 150, 104))
    if ours >= 0:                                                                        # our pink ribbon, folded at the ends
        y7 = round(rows_y[ours])
        rect(SX0-4, y7+3, SX0+4, y7+hr+2, (140, 8, 78)); rect(SX1-3, y7+3, SX1+4, y7+hr+2, (140, 8, 78))
        rect(SX0-2, y7-1, SX1+2, y7+hr-1, (226, 26, 126)); rect(SX0-2, y7-1, SX1+2, y7, (255, 110, 184)); rect(SX0-2, y7+hr-1, SX1+2, y7+hr-1, (150, 8, 86))
        for x in range(SX0+1, SX1+1, 4): dot(x, y7+2, (255, 176, 220)); dot(x, y7+hr-3, (255, 176, 220))
    def tab(i0, i1, col, dk, hi):
        ya, yb = round(rows_y[i0]), round(rows_y[i1])+hr-1; ym = (ya+yb)//2
        rect(SX1-4, ya, SX1+3, yb, dk); rect(SX1-4, ya, SX1+2, yb, col); rect(SX1-4, ya, SX1-4, yb, hi)
        x1 = GW-4; h = 8
        for k in range(-h, h+1):
            rect(SX1+5, ym+k+2, x1-max(0, 4-abs(k))+1, ym+k+2, (36, 18, 18))
        for k in range(-h, h+1):
            e = x1-max(0, 5-abs(k)); rect(SX1+3, ym+k, e, ym+k, col if abs(k) < h else dk)
            if abs(k) == h-2:
                for x in range(SX1+6, e-1, 3): dot(x, ym+k, hi)
        rect(SX1+3, ym-h, x1, ym-h, hi); return ym
    look = dict(promo=((26, 138, 78), (10, 84, 46), (120, 222, 156), (6, 60, 32)), playoff=((34, 112, 200), (14, 60, 132), (140, 204, 255), (10, 40, 96)))
    TAB = [(tab(i0, i1, *look[zone][:3]), words[zone], look[zone][3]) for zone, i0, i1 in _groups(zones)]
    # ---- the mantel beam (light2 is filled below), stone fireplace, fire
    rect(0, MY+16, GW, GH, (70, 58, 74))
    for row, y in enumerate(range(MY+16, GH, 8)):
        for x in range(-6+(row % 2)*8, GW, 17):
            t = (math.sin(row*31.7+x*7.3)*431) % 1; c = np.array((122, 104, 118))*(.72+.4*t); rect(x+1, y+1, x+15, y+7, c); rect(x+1, y+1, x+15, y+1, c*1.22); rect(x+1, y+7, x+15, y+7, c*.7)
    FX0, FX1 = 72, 198
    rect(FX0-5, MY+16, FX1+5, FB, (52, 40, 56)); rect(FX0, MY+18, FX1, FB, (22, 8, 14))
    t = np.clip((gy-(MY+18))/(FB-MY-20), 0, 1); hh = np.abs(gx-(FX0+FX1)/2)/((FX1-FX0)/2); m = (gx >= FX0) & (gx <= FX1) & (gy >= MY+18) & (gy < FB)
    glowf = np.clip(t*1.25-hh*.7, 0, 1); q = np.round((glowf+(B4-.5)*.12)*6)/6; low[m] = (np.array((22, 8, 14))+q[..., None]*np.array((150, 46, 12)))[m]
    for x0, x1, y, c in ((98, 172, FB-7, (92, 48, 30)), (106, 164, FB-14, (112, 60, 36))):
        rect(x0, y, x1, y+5, c); rect(x0, y, x1, y, np.array(c)*1.5); rect(x0-3, y, x0, y+5, (196, 142, 88)); rect(x1, y, x1+3, y+5, (196, 142, 88)); rect(x0-2, y+2, x0-1, y+3, (120, 74, 44)); rect(x1+1, y+2, x1+2, y+3, (120, 74, 44))
    def flame(k, c, base):
        for x in range(98, 174):
            u = (x-135.5)/38; h = (1-u*u)*(54 if story else 33)*k*(.62+.30*math.sin(x*.42+1.2)+.16*math.sin(x*.95+.4)+.08*math.sin(x*1.9))
            if h > 0: rect(x, base-h, x, base, c)
    flame(1, (214, 52, 20), FB-11); flame(.8, (255, 116, 24), FB-11); flame(.58, (255, 186, 52), FB-11); flame(.33, (255, 244, 186), FB-11)
    rect(106, FB-10, 164, FB-1, (112, 50, 30)); rect(106, FB-10, 164, FB-10, (255, 150, 50))
    gm = np.exp(-(((gx-135.5)/34)**2+((gy-(FB-16))/(34 if story else 20))**2))[..., None]*np.array((150, 62, 12)); gm[:MY+17] *= .25; light2 += gm; keepm[MY+18:FB, FX0:FX1] = low[MY+18:FB, FX0:FX1].max(2) > 200
    for _ in range(16): x, y = r.randrange(96, 176), r.randrange(MY+20, FB-30); dot(x, y, (255, 190, 80)); glowbox(x, y, x, y, (160, 90, 20))
    rect(0, MY, GW, MY+15, (120, 66, 38)); rect(0, MY, GW, MY+1, (186, 116, 66)); rect(0, MY+13, GW, MY+15, (70, 34, 24))
    for y in range(MY+2, MY+13):
        for x in range(GW):
            if math.sin(x*.04+y*1.9+math.sin(x*.09)) > .72: low[y, x] *= .84
    rect(0, MY+16, GW, MY+17, (38, 18, 20))
    STK = ["....t.........", "....t.........", "..WWWWWWWWWW..", ".WWWWWWWWWWWw.", ".WWWWWWWWWWWw.", "..wwwwwwwwww..", "...CCCCCCCc...", "...CCCCCCCc...", "...LLLLLLLl...", "...CCCCCCCc...", "...CCCCCCCc...", "...LLLLLLLl...", "...CCCCCCCc...", "...CCCCCCCCc..", "..CCCCCCCWWw..", ".CCCCCCCCWWw..", "WWCCCCCCCWWw..", "WWWCCCCCCCc...", "WWWCCCCCCc....", ".WWccccc......"]
    def stocking(x, y, c, cuff=SNOW):
        c = np.array(c); STK_ = [r.ljust(14, '.') for r in STK]
        for j, row in enumerate(STK_):                                                       # shadow on the stones
            for i, ch in enumerate(row):
                if ch not in '.t': dot(x+i+2, y+j+2, (44, 34, 50))
        sprite(STK_, x, y, {'C': c, 'c': c*.66, 'L': np.minimum(255, c*.6+110), 'l': c*.8+30, 'W': cuff, 'w': SNOW2, 't': (210, 180, 130)})
    if xmas:
        for x, c in ((12, RED), (39, GREEN), (217, HOT), (244, RED)): stocking(x, MY+17, c)
    if story:                                                                                # hearth, floor, rug and gifts
        rect(0, FB, GW, FB+5, (150, 134, 150)); rect(0, FB, GW, FB, (206, 188, 196)); rect(0, FB+5, GW, FB+6, (56, 40, 50))
        for y in range(FB+7, GH):
            for x in range(GW):
                b_ = (y-FB-7)//9; low[y, x] = np.array((96, 52, 34))*(.8+.25*((math.sin(b_*17.3+((x+b_*37)//58)*5.1)*91) % 1))*(.6 if (y-FB-7) % 9 == 8 or (x+b_*37) % 58 == 0 else 1)
        rg = ((gx-135)/92)**2+((gy-(GH-10))/17)**2; low[rg <= 1] = (150, 20, 46); low[(rg <= .8) & (rg > .68)] = GOLD; low[(rg <= .5) & (((gx//5)+(gy//3)) % 2 == 0)] = (186, 34, 60)
        light2 += np.exp(-(((gx-135.5)/70)**2+((gy-FB-10)/18)**2))[..., None]*np.array((96, 42, 10))
    # things on the mantel
    def candle(x, h):
        rect(x, MY-h, x+4, MY-1, (246, 232, 210)); rect(x+4, MY-h, x+4, MY-1, (206, 184, 160)); rect(x-1, MY-2, x+5, MY-1, GOLD); rect(x+2, MY-h-2, x+2, MY-h-1, INK)
        for dx, dy, c in ((0, -3, (255, 160, 40)), (0, -4, (255, 220, 110)), (0, -5, (255, 236, 160)), (-1, -4, (255, 160, 40)), (1, -4, (255, 160, 40)), (0, -6, (255, 190, 80)), (-1, -3, (255, 130, 30)), (1, -3, (255, 130, 30))): dot(x+2+dx, MY-h+dy, c)
        glowbox(x, MY-h-7, x+4, MY-h-2, (170, 100, 24)); glowbox(x-4, MY-h-11, x+8, MY-h+3, (90, 50, 10), True)
    def gift(x, w, h, c, rb, MY=MY):
        rect(x, MY-h, x+w, MY-1, c); rect(x, MY-h, x+w, MY-h+2, np.minimum(255, np.array(c)*1.2)); rect(x+w, MY-h, x+w, MY-1, np.array(c)*.7); rect(x+w//2-1, MY-h, x+w//2+1, MY-1, rb); rect(x-1, MY-h+3, x+w+1, MY-h+3, np.array(c)*.7)
        rect(x+w//2-4, MY-h-3, x+w//2-2, MY-h-1, rb); rect(x+w//2+2, MY-h-3, x+w//2+4, MY-h-1, rb)
    if story and xmas:
        gift(14, 26, 22, (30, 120, 70), GOLD, GH-8); gift(33, 18, 13, HOT, SNOW, GH-3); gift(222, 24, 19, (40, 78, 170), SNOW, GH-10); gift(238, 22, 14, RED, GOLD, GH-3)
    FH_ = 60 if story else 52
    flamingo(222, MY-FH_, FH_, mirror=False, scarf=not spring, hat=xmas)
    candle(263, 12)
    im = expose(.95)
    if story and not xmas:                                                               # our crest where the wreath hangs at Christmas
        _stamp(im, _fit(rows[ours]['crest'] if ours >= 0 else None, 232), W/2, 148, .5, 8)
    SC = (SX0+SX1+1)/2*C; HY = (SY0+13.5)*C
    TY = 352 if story else 124
    T = sign('CLASSIFICA', 84, (255, 246, 226), (255, 212, 110), (196, 24, 44), (58, 8, 22), 690)
    glow(T, W/2, TY, (255, 120, 40), 26, .55); put(T, W/2, TY)
    INKB, REDB = (74, 32, 24), (176, 20, 40)
    put(text(words['group'], INKB, 21, 1, width=440), 54, HY, 'l')
    XS = dict(PT=550, V=617, N=664, P=711, GOL=786)
    for k, x in XS.items(): put(text(k, REDB if k == 'PT' else INKB, 21, 1), x, HY)
    for i, row in enumerate(rows):
        y = (round(rows_y[i])+hr/2-.5)*C; o = i == ours; ink = WHITE if o else INKB; sh = (120, 0, 66) if o else None; zone = ZC.get(zones[i])
        put(text(str(row['pos']), WHITE if zone or o else INKB, 28, 2), 80, y, shadow=zone[2] if zone else sh, off=3)
        _stamp(im, _fit(row['crest'], min(62 if story else 54, hr*4-2)), 142 if story else 140, y, .35, 3)
        put(text(row['team'], ink, 28, 2, width=326), 178 if story else 176, y, 'l', shadow=sh, off=3)
        put(text(str(row['pt']), LGOLD if o else REDB, 35, 3), XS['PT'], y, shadow=sh, off=3)
        for a, q in ((XS['V'], row['v']), (XS['N'], row['n']), (XS['P'], row['p'])): put(text(str(q), ink, 28 if q < 10 else 21, 2), a, y, shadow=sh, off=3)
        put(text(f"{row['gf']}:{row['gs']}", ink, 21, 1, width=84), XS['GOL'], y, shadow=sh, off=2)
    for ym, lb, dk in TAB: put(text(lb, WHITE, 21, 2, width=184), (SX1+4+GW-6)/2*C-10, (ym+.5)*C, shadow=dk, off=3)
    fa = text(words['round'], GOLD, 28, 2); put(fa, W/2, TY-74, shadow=INK)
    bn = text(words['wish'], LGOLD, 42, 4); glow(bn, W/2, (MY+7.5)*C, (255, 150, 40), 9, .5); put(bn, W/2, (MY+7.5)*C, shadow=(60, 24, 18), off=5)
    return finish(None, .34)


def _condominio(rows, ours, zones, words, story, season):
    """A building with a floor for each team; we live on the balcony with the flamingo."""
    g = _kit(story, season)
    (rect, dot, sprite, fir, expose, text, put, glow, finish, light, light2, low, GH, H, gx, gy, SNOW, SNOW2, SNOW3) = (
        g.rect, g.dot, g.sprite, g.fir, g.expose, g.text, g.put, g.glow, g.finish, g.light, g.light2, g.low, g.GH, g.H, g.gx, g.gy,
        g.SNOW, g.SNOW2, g.SNOW3)
    xmas, spring, n_ = season == 'natale', season == 'primavera', len(rows)
    rnd = random.Random(26)
    GOLD, RED = (255, 214, 92), (226, 44, 52)
    FH = min(24, (260 if story else 234)//n_)  # cells per floor (thirteen teams: as drawn)
    TOP = (384 if story else 303)-n_*FH        # the first floor's top row: the ground stays where it is
    BX0, BX1 = 5, 208                         # the building
    BOT = TOP+n_*FH
    GROUND = BOT

    # ------------------------------------------------------------------ sky
    stops = [(0, (13, 10, 44)), (.45, (38, 24, 92)), (.78, (92, 42, 122)), (1, (168, 72, 132))]
    bands = 14
    f = np.clip(gy/GROUND, 0, 1)*bands
    f = (np.floor(f)+(BAYER[gy % 4, gx % 4] < (f % 1)))/bands
    for i in range(3):
        low[..., i] = np.interp(f, [s[0] for s in stops], [s[1][i] for s in stops])
    for _ in range(150 if story else 90):
        x, y = rnd.randrange(GW), rnd.randrange(int(GROUND*.6))
        c = rnd.choice(((255, 255, 255), (190, 210, 255), (255, 210, 235)))
        k = rnd.choice((.45, .7, 1))
        dot(x, y, low[y, x]*(1-k)+np.array(c)*k)
        if k == 1 and rnd.random() < .22:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if 0 <= x+dx < GW and y+dy >= 0: low[y+dy, x+dx] = low[y+dy, x+dx]*.55+np.array(c)*.45

    # moon, with our sleigh crossing it
    MX, MY, MR = (205, 36, 25) if story else (243, 25, 19)
    d2 = (gx-MX)**2+(gy-MY)**2
    m = d2 <= MR*MR
    moon = m.copy()
    low[m] = (255, 240, 206)
    low[m & ((gx-MX+5)**2+(gy-MY+4)**2 > (MR-2)**2)] = (244, 212, 170)
    for cx, cy, r in ((-8, 5, 3), (5, -9, 4), (9, 6, 2), (-3, -3, 2), (0, 11, 2)):
        k = MR/19
        cr = (gx-MX-cx*k)**2+(gy-MY-cy*k)**2 <= (r*k)**2
        low[cr & m] = (234, 200, 160)
    light2[m] = (120, 94, 74)

    if xmas: g.sleigh(MX+4 if story else MX+2, MY-2)

    # ------------------------------------------------------------------ far skyline: hills, the castle, snowy roofs
    hz = GROUND+4
    for x in range(GW):
        h1 = 34+9*math.sin(x*.03+2.2)+4*math.sin(x*.09)
        low[int(hz-h1):hz, x] = (62, 34, 100)
        if int(hz-h1) >= 0: low[int(hz-h1), x] = (126, 88, 156)
    def far_house(x, w, h, c=(44, 24, 78)):
        y = hz-h
        rect(x, y, x+w, hz, c)
        for k in range(w//2+2):
            rect(x-1+k, y-1-k//1, x+w+1-k, y-1-k, (*SNOW3,) if k < 2 else (190, 196, 236))
        for yy in range(y+3, hz-2, 5):
            for xx in range(x+2, x+w-1, 4):
                if rnd.random() < .6: rect(xx, yy, xx+1, yy+1, (255, 190, 90)); rect(xx, yy, xx+1, yy+1, (70, 44, 14), light)
    for x, w, h in ((-4, 12, 30), (221, 13, 26), (237, 11, 36), (251, 13, 22), (262, 12, 40)): far_house(x, w, h)

    # ------------------------------------------------------------------ the building
    SHADE = np.ones(GW, np.float32)
    SHADE[BX0:BX0+3] = 1.18; SHADE[BX1-8:BX1+1] = np.linspace(.96, .74, 9)
    def brick(y0, y1, base, joint):
        for y in range(y0, y1+1):
            row = (y-y0)//3
            for x in range(BX0, BX1+1):
                j = (y-y0) % 3 == 2 or (x+(row % 2)*4) % 8 == 0
                c = np.array(joint if j else base, np.float32)
                if not j:
                    t = (math.sin(row*91.7+((x+(row % 2)*4)//8)*47.3+y0)*9871.3) % 1
                    c = c*(.86+.3*t)
                low[y, x] = np.clip(c*SHADE[x], 0, 255)

    def pane(x0, y0, x1, y1, zone, points):
        """Points: a lit pane in the colour of the zone (soft white for the others). V N P and goals: dark glass, light digits."""
        if points and zone: hi, mid, lo, fr, g = ZT[zone]
        elif points: hi, mid, lo, fr, g = (255, 252, 246), (232, 224, 236), (196, 184, 212), (40, 18, 48), (44, 38, 56)
        else:
            c = np.array(ZW[zone][1] if zone else (40, 20, 58), np.float32)
            hi, mid, lo, fr, g = c*.62+10, c*.46, c*.38, c*.24, None
        rect(x0-1, y0-1, x1+1, y1+1, fr)
        for y in range(y0, y1+1):
            for x in range(x0, x1+1): low[y, x] = hi if y == y0 or (points and y == y0+1) else lo if y == y1 else mid
        rect(x0-2, y1+2, x1+2, y1+2, SNOW); rect(x0-2, y1+3, x1+2, y1+3, SNOW2)
        if g is not None: rect(x0, y0, x1, y1, np.array(g, np.float32), light)

    # x of every column (cells): crest window, points window, V N P, goals
    XC, XPT, XV, XN, XP, XG = (21, 37), (126, 142), (147, 156), (159, 168), (171, 180), (184, 204)
    fy = [TOP+i*FH for i in range(n_)]
    ZONE = ['noi' if i == ours else 'spar' if z == 'playoff' else z for i, z in enumerate(zones)]
    ZW = dict(promo=((20, 112, 70), (12, 78, 54)), spar=((30, 88, 176), (20, 60, 132)), noi=((168, 28, 108), (116, 12, 80)))
    ZT = dict(promo=((214, 255, 226), (120, 240, 160), (56, 190, 108), (8, 58, 38), (20, 96, 48)), spar=((216, 240, 255), (134, 206, 255), (70, 150, 236), (12, 40, 100), (18, 64, 120)),
              noi=((255, 226, 244), (255, 160, 214), (255, 84, 168), (110, 8, 64), (120, 16, 74)))
    WALLS = [((92, 40, 66), (62, 26, 56)), ((78, 34, 70), (54, 22, 58))]
    for i in range(n_):
        y = fy[i]
        base, joint = ZW[ZONE[i]] if ZONE[i] else WALLS[i % 2]
        brick(y, y+FH-1, base, joint)
    for i in range(n_):
        y = fy[i]
        pane(XPT[0], y+3, XPT[1], y+FH-5, ZONE[i], True)
        for a in (XV, XN, XP, XG): pane(a[0], y+3, a[1], y+FH-5, ZONE[i], False)

    # side walls: stone corners on the left edge, a drainpipe on the right
    for y in range(TOP, BOT):
        rect(BX0, y, BX0+(2 if (y//4) % 2 else 1), y, (140, 100, 132))
        dot(BX1-1, y, (36, 16, 44)); dot(BX1, y, (90, 60, 100))

    # floor slabs: snowy ledge, icicles, and the string of lights that says promotion / play-off
    CORD = (22, 48, 34)
    def bulbs(y, cols, x0=BX0+2, x1=BX1-2, step=6, span=24, power=1.):
        for x in range(x0, x1+1):
            sag = round(1.4*math.sin(math.pi*((x-x0) % span)/span))
            dot(x, y+sag, CORD)
        for k, x in enumerate(range(x0+3, x1-1, step)):
            sag = round(1.4*math.sin(math.pi*((x-x0) % span)/span))
            c = np.array(cols[k % len(cols)], np.float32)
            for dx, dy, q in ((0, 1, 1), (1, 1, 1), (0, 2, .8), (1, 2, .8)):
                dot(x+dx, y+sag+dy, np.clip(c*q+(60 if (dx, dy) == (0, 1) else 0), 0, 255))
            for dx in (-1, 0, 1, 2):
                for dy in (0, 1, 2, 3):
                    if 0 <= y+sag+dy < GH: light[y+sag+dy, x+dx] = np.maximum(light[y+sag+dy, x+dx], c*.62*power)
    string = [(255, 70, 70), (255, 206, 84), (110, 235, 140), (110, 200, 255), (255, 120, 200)] if xmas else [(255, 206, 110), (255, 226, 160)]
    def ledge(y, x0, x1, seed):
        r = random.Random(seed)
        rect(x0-1, y+1, x1+1, y+1, (34, 14, 44))
        rect(x0-2, y-1, x1+2, y, SNOW); rect(x0-1, y+0, x1+1, y, SNOW2)
        x = x0-2
        while x < x1+2:                                  # uneven snow: humps above, drips below
            w = r.randrange(4, 12)
            if r.random() < .55: rect(x+1, y-2, min(x1+1, x+w-1), y-2, SNOW)
            if r.random() < .5: rect(x, y+1, min(x1+1, x+w//2), y+1, SNOW2)
            if spring:                                   # flowers on the sill
                for q in range(x+1, min(x1, x+w), 3): dot(q, y-2-(q % 2), r.choice((PINK, HOT, WHITE, (255, 214, 92))))
            x += w
    for i in range(n_):
        ledge(fy[i]+FH-2, BX0, BX1, i)
    for i in range(n_):
        bulbs(fy[i]-1 if i else TOP-1, string)

    # ------------------------------------------------------------------ roof: cornice with the column names, snow, chimney
    CY = TOP-10
    rect(BX0-3, CY, BX1+3, TOP-2, (42, 18, 52)); rect(BX0-3, TOP-2, BX1+3, TOP-2, (92, 58, 104)); rect(BX0-3, CY, BX1+3, CY, (112, 74, 122))
    RY = CY-1
    for x in range(BX0-5, BX1+6):
        h = 3.4+1.5*math.sin(x*.11+1)+.9*math.sin(x*.31)
        rect(x, int(RY-h), x, RY, SNOW); rect(x, RY, x, RY+(1 if math.sin(x*.7) > .2 else 0), SNOW2)
    ROOF = RY-3
    # chimney
    hx = 186
    rect(hx, ROOF-13, hx+13, ROOF+1, (120, 48, 58))
    for y in range(ROOF-13, ROOF+1, 3): rect(hx, y, hx+13, y, (84, 28, 46))
    for y in range(ROOF-13, ROOF+1): 
        for x in range(hx, hx+14):
            if (x+((y-ROOF) // 3 % 2)*3) % 6 == 0: dot(x, y, (84, 28, 46))
    rect(hx+11, ROOF-13, hx+13, ROOF+1, (84, 28, 46))
    rect(hx-1, ROOF-15, hx+14, ROOF-13, (92, 40, 58)); rect(hx-2, ROOF-17, hx+15, ROOF-15, SNOW); rect(hx-1, ROOF-14, hx+3, ROOF-14, SNOW2); rect(hx+8, ROOF-14, hx+12, ROOF-14, SNOW2)
    if xmas:                                             # somebody is stuck in the chimney
        LEGS = [".KKK......KKK.", ".KKKK....KKKK.", "..KKK....KKK..", "..WWW....WWW..", "..RRR....RRR..", "...RRR..RRR...", "...RRR..RRR...", "...rRRRRRRr...", "...rRRRRRRr..."]
        sprite(LEGS, hx, ROOF-26, {'K': (92, 58, 62), 'W': SNOW, 'R': RED, 'r': (160, 20, 40)})
    # ------------------------------------------------------------------ ground
    for x in range(GW):
        h = max(2, 2.6+2*math.sin(x*.045+.6)+1.2*math.sin(x*.13))
        t = int(GROUND-h)
        low[t:, x] = SNOW
        low[t, x] = (255, 255, 255)
    tones = ((228, 235, 255), (206, 217, 248), (184, 197, 238), (164, 178, 226), (146, 160, 214)) if not spring else \
        ((104, 190, 98), (82, 166, 90), (62, 142, 84), (46, 118, 78), (34, 96, 70))
    DR = [(*shape, tone_) for shape, tone_ in zip(((8, 3, .05, 0), (17, 4, .037, 2), (31, 5, .028, 4.2), (52, 6, .024, 1.1), (74, 6, .03, 3)), tones)]
    for off, amp, fr, ph, col in DR:
        for x in range(GW):
            yt = int(GROUND+off+amp*math.sin(x*fr+ph)+.35*amp*math.sin(x*fr*2.7+ph*2))
            if yt < GH:
                low[yt:, x] = col
                low[yt, x] = np.minimum(255, np.array(col)+20)
                if yt+1 < GH and x % 2: low[yt+1, x] = np.minimum(255, np.array(col)+10)
    if story and not spring:                             # our footprints, up to the door
        for k in range(11):
            x, y = 150-k*5+(3 if k % 2 else -3)+round(6*math.sin(k*.6)), GH-10-k*7
            for dx, dy in ((0, 0), (0, -1), (0, -2), (-1, -1), (-2, -2), (1, -1), (2, -2)):
                if y+dy > GROUND+56: low[y+dy, x+dx] = (112, 124, 186)
    # front path of warm light from the ground floor
    for x0, x1 in ((XPT[0], XPT[1]),):
        for y in range(GROUND+1, GROUND+9):
            k = y-GROUND
            light[y, max(0, x0-k):x1+k] = np.maximum(light[y, max(0, x0-k):x1+k], np.array((60, 34, 6))*(1-k/10))

    def snowman(cx, base):
        for r, cy in ((7, base-6), (5, base-16)):
            mm = (gx-cx)**2+(gy-cy)**2 <= r*r+1
            low[mm] = SNOW; low[mm & ((gx-cx)*.8+(gy-cy)*.6 > r*.35)] = SNOW2
        rect(cx-5, base-13, cx+5, base-12, HOT); rect(cx+3, base-11, cx+5, base-7, HOT); dot(cx+4, base-9, WHITE); dot(cx-2, base-13, WHITE); dot(cx+2, base-12, WHITE)
        dot(cx-2, base-18, INK); dot(cx+2, base-18, INK); rect(cx-1, base-16, cx-4, base-16, (255, 140, 40)); rect(cx-4, base-16, cx-1, base-16, (255, 140, 40))
        dot(cx, base-8, INK); dot(cx, base-5, INK)
        rect(cx-6, base-21, cx+6, base-21, INK); rect(cx-4, base-27, cx+4, base-22, INK); rect(cx-4, base-23, cx+4, base-23, HOT)

    if story:
        fir(246, GROUND+18, 74, xmas, 4); fir(18, GROUND+58, 46, xmas, 8)
        if not spring: snowman(222, GROUND+52)
        fir(262, GROUND+84, 40, xmas, 12); fir(52, GROUND+84, 24, lit=False, seed=3)
    else:
        fir(247, GROUND+20, 66, xmas, 4)
        if not spring: snowman(17, GROUND+31)

    # ------------------------------------------------------------------ our balcony and the flamingo
    sil = np.zeros((GH, GW), bool)
    if ours >= 0:
        by = fy[ours]+FH-2
        BXE = 265
        rect(BX1+1, by, BXE, by+2, (120, 14, 80)); rect(BX1+1, by+3, BXE-3, by+3, (70, 6, 50))
        for k in range(9): rect(BX1+1, by+4+k, BX1+1+(9-k), by+4+k, (92, 10, 64))         # bracket
        rect(BX1, by-1, BXE+1, by-1, SNOW); rect(BX1, by-2, BXE, by-2, SNOW)
        FHGT = 57 if story else 50
        g.flamingo(BX1+8, by-1-FHGT, FHGT, mirror=False, scarf=not spring, hat=xmas)
        sil = g.SIL
        for x in range(BX1+3, BXE+1, 4): rect(x, by-9, x, by-3, (120, 14, 80))            # the railing in front, with pink bulbs
        rect(BX1+1, by-10, BXE+1, by-10, (190, 30, 124)); rect(BX1+1, by-11, BXE+1, by-11, SNOW)
        bulbs(by-9, [PINK, (255, 230, 246), GOLD], BX1+1, BXE, 6, 22, 1.1)

    # ------------------------------------------------------------------ full size: light, crests, texts
    im = expose(1., ((light.max(2) > 88) & (gy < GROUND)) | moon, .65)      # glass and bulbs keep their own colours under the glow

    mid = lambda a: (a[0]+a[1]+1)*C/2
    for i, row in enumerate(rows):
        y = (fy[i]+(FH-2)/2)*C; ink = dict(promo=(4, 54, 32), spar=(8, 34, 92), noi=(92, 0, 56)).get(ZONE[i], (52, 22, 58))
        put(text(str(row['pos']), WHITE, 28, 2), 13.5*C, y, shadow=INK)
        crest = _fit(row['crest'], min(62 if story else 56, FH*4-14))
        if crest:                                                       # die-cut white edge, no box behind
            pad = Image.new('L', (crest.width+10, crest.height+10)); pad.paste(crest.getchannel('A'), (5, 5))
            ring = pad.filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 20 else 0)
            sticker = Image.new('RGBA', pad.size, (250, 248, 255, 255)); sticker.putalpha(ring); sticker.alpha_composite(crest, (5, 5))
            _stamp(im, sticker, mid(XC), y, .6, 4)
        nm = text(row['team'], WHITE, 28, 2, width=324)
        if i == ours: glow(nm, 41.5*C+nm.width/2, y, HOT, 8, .8)
        put(nm, 41.5*C, y, 'l', shadow=INK, off=3)
        put(text(str(row['pt']), ink, 35, 2), mid(XPT)+1, y)
        for a, q in ((XV, row['v']), (XN, row['n']), (XP, row['p'])): put(text(str(q), WHITE, 28 if q < 10 else 21, 2 if q < 10 else 1), mid(a)+1, y)
        put(text(f"{row['gf']}:{row['gs']}", WHITE, 21, 1, width=82), mid(XG)+1, y)
    hyy = (CY+4.3)*C
    for a, t in ((XPT, 'PT'), (XV, 'V'), (XN, 'N'), (XP, 'P'), (XG, 'GOL')): put(text(t, WHITE, 21, 1), mid(a), hyy)
    put(text(words['group'], WHITE, 21, 1, width=440), 10*C, hyy, 'l')

    # the rooftop sign: CLASSIFICA in neon, with snow on the letters
    TCX, SZ = (BX0+hx-4)/2*C, 85
    TCY = (ROOF-5)*C-SZ/2-12
    sign = text('CLASSIFICA', (255, 246, 252), SZ, 0, 'CRT Scoreboard', 672)
    x0 = round(TCX-sign.width/2); y1 = round(TCY+sign.height/2)
    dr = ImageDraw.Draw(im)
    for k in range(5):                                          # scaffold
        xx = round((x0+30+k*(sign.width-60)/4)/C)*C
        dr.rectangle((xx, y1, xx+7, (ROOF+2)*C), fill=(60, 40, 84)); 
    dr.rectangle((x0-12, y1+4, x0+sign.width+12, y1+11), fill=(60, 40, 84))
    back = np.asarray(sign.getchannel('A')); pad = 14
    bb = np.pad(back, pad); tube = _grow(bb, 13)
    o = np.zeros((*tube.shape, 4), np.uint8); o[tube > 0] = (*HOT, 255); inner = _grow(bb, 5) > 0; o[inner] = (255, 178, 220, 255)
    rows_ = np.arange(tube.shape[0])[:, None]*np.ones(tube.shape, int); o[inner & (rows_ > tube.shape[0]*.62)] = (255, 132, 198, 255)
    plate = Image.fromarray(o)
    dk = np.zeros_like(o); dk[_grow(tube, 9) > 0] = (60, 4, 44, 255)
    glow(plate, TCX, TCY, HOT, 34, 1.3); glow(plate, TCX, TCY, HOT, 12, .9)
    put(Image.fromarray(dk), TCX, TCY); put(plate, TCX, TCY)
    px, py = round(TCX-plate.width/2), round(TCY-plate.height/2)
    r = random.Random(3); tb = tube > 0                          # snow caps on every upward edge
    for gx0 in range(0, tube.shape[1]-C+1, C):
        col = tb[:, gx0+1]
        for yy in range(1, len(col)):
            if col[yy] and not col[yy-1]:
                if yy < 30 or r.random() < .75:
                    h = r.choice((8, 8, 12)) if yy < 30 else 4
                    dr.rectangle((px+gx0, py+yy-h+4, px+gx0+C-1, py+yy+3), fill=SNOW)
                    if yy < 30 and r.random() < .35: dr.rectangle((px+gx0, py+yy+4, px+gx0+C-1, py+yy+7+r.choice((0, 4))), fill=SNOW2)

    FA = text(words['round'], GOLD, 35, 3)
    fay = TCY-SZ/2-44
    glow(FA, TCX, fay, (255, 150, 40), 12, .9); put(FA, TCX, fay, shadow=INK)

    BN = text(words['wish'], (214, 24, 60) if xmas else HOT, 70 if story else 63, 5, width=640)
    bny = (GROUND+(32 if story else 18))*C
    bcx = 118*C if not story else 118*C
    ws = Image.new('RGBA', BN.size, (255, 255, 255, 255)); ws.putalpha(BN.getchannel('A'))
    im.alpha_composite(ws, (round(bcx-BN.width/2)-4, round(bny-BN.height/2)-4)); put(BN, bcx, bny, shadow=(120, 130, 190) if not spring else (24, 72, 56), off=6)
    # promotion and play-off: a bracket along the floors and a lit sign hanging from the wall
    def zone_sign(i0, i1, label, col, dark, pale, up=False):
        dr = ImageDraw.Draw(im); X = (BX1+3)*C; ya, yb = fy[i0]*C+6, (fy[i1]+FH)*C-10; ym = ((ya+34) if up else (ya+yb)//2)//C*C
        dr.rectangle((X-4, ya-4, X+15, yb+4), fill=INK); dr.rectangle((X, ya, X+11, yb), fill=col); dr.rectangle((X, ya, X+3, yb), fill=pale)
        for yy in (ya, yb-7): dr.rectangle((X-12, yy, X+11, yy+7), fill=col)
        x0, x1, h = X+24, W-10, 28
        dr.rectangle((X+12, ym-4, x0, ym+3), fill=col)
        lab = text(label, WHITE, 21, 2, width=x1-x0-20)
        plate = Image.new('RGBA', (x1-x0, 2*h), (*col, 255)); glow(plate, (x0+x1)/2, ym, col, 16, .75); dr = ImageDraw.Draw(im)
        dr.rectangle((x0-4, ym-h-4, x1+4, ym+h+4), fill=INK); dr.rectangle((x0, ym-h, x1, ym+h), fill=col); dr.rectangle((x0+4, ym-h+4, x1-4, ym+h-4), fill=dark)
        put(lab, (x0+x1)/2, ym+1, shadow=INK, off=3)
        r = random.Random(i0)
        for xx in range(x0-4, x1+4, C):
            h_ = 8+4*r.choice((0, 0, 1)); dr.rectangle((xx, ym-h-4-h_, xx+C-1, ym-h-1), fill=SNOW)
            if r.random() < .3: dr.rectangle((xx, ym-h, xx+C-1, ym-h+3), fill=SNOW2)
    look = dict(promo=((60, 214, 124), (10, 82, 50), (200, 255, 220)), playoff=((84, 178, 255), (16, 58, 132), (214, 238, 255)))
    for zone, i0, i1 in _groups(zones):
        zone_sign(i0, i1, words[zone], *look[zone], i1-i0 < 2)

    # ------------------------------------------------------------------ falling snow and the CRT finish
    fl = np.zeros((GH, GW), np.float32)
    r = random.Random(77)
    safe = np.zeros((GH, GW), bool); safe[TOP-13:BOT, BX0:BX1-1] = True; safe[int((TCY-SZ)/C):ROOF, 20:190] = True; safe[GROUND+4:, 20:200] = True
    safe[TOP-4:TOP+5*FH, BX1:] = True; safe |= _grow(sil, 3) > 0
    for _ in range((420 if story else 300)//(2 if spring else 1)):
        x, y = r.randrange(1, GW-1), r.randrange(1, GH-1)
        if safe[y, x]: continue
        if r.random() < .22:
            for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)): fl[min(GH-1, y+dy), min(GW-1, x+dx)] = .95
        else: fl[y, x] = r.choice((.45, .7, .9))
    return finish(np.repeat(np.repeat(fl, C, 0), C, 1)[:H, :W, None], .26, (255, 176, 214) if spring else SNOW, .32)


# --- the data -------------------------------------------------------------------------------------------------
def _groups(zones):
    """[(zone, first row, last row)] of the coloured places, one group for each zone."""
    out = []
    for zone in ('promo', 'playoff'):
        places = [i for i, z in enumerate(zones) if z == zone]
        if places:
            out.append((zone, places[0], places[-1]))
    return out


def _fit(crest, size):
    if crest is None:
        return None
    crest = crest.copy(); crest.thumbnail((size, size), Image.Resampling.LANCZOS)
    return crest


def _stamp(im, picture, x, y, shade, off):
    """A crest centred on (x, y), with a soft-edged shadow."""
    if picture is None:
        return
    dark = Image.new('RGBA', picture.size, (*INK, 255)); dark.putalpha(picture.getchannel('A').point(lambda v: int(v*shade)))
    px, py = round(x-picture.width/2), round(y-picture.height/2)
    im.paste(dark, (px+off, py+off), dark); im.paste(picture, (px, py), picture)


@functools.lru_cache(32)
def _team_crest(slug):
    return Image.open(ROOT/'assets'/'stemmi'/f'{slug}.png').convert('RGBA')


def season(day=None):
    day = day or dt.date.today()
    if (day.month == 12 and day.day >= 8) or (day.month == 1 and day.day <= 6):
        return 'natale'
    return 'primavera' if 3 <= day.month <= 10 else 'inverno'


def round_words(label, teams):
    """'GIORNATA 13' with thirteen teams -> 'FINE ANDATA' (the last round of each half has its own name)."""
    found = re.search(r'\d+', str(label or ''))
    half = teams if teams % 2 else teams-1
    if found and int(found.group()) in (half, 2*half):
        return 'FINE ANDATA' if int(found.group()) == half else 'FINE CAMPIONATO'
    return str(label or '').upper()


def render(config, logo=None, format='Post 4:5', when=None):
    """The poster (RGB, 1080 px wide) of a Classifica config with special = 'camino' or 'condominio'."""
    import classifica_renderer as cr
    import crests
    import renderer
    from poster_renderer import plain
    rows, ours = [], -1
    for i, row in enumerate(cr.active_rows(config)[:16]):
        mine = cr.is_ours(row['team'], config['our_team'])
        if mine:
            ours = i
            crest = renderer.clean_logo(logo, 120, True, 2) if logo else None
        else:
            slug = crests.match(row['team']); crest = _team_crest(slug) if slug else None
        rows.append(dict(row, pos=int(row.get('pos') or i+1), team=plain(row['team']), crest=crest))
    if not rows:
        raise ValueError('La classifica è vuota.')
    zones = [cr.zone_of(i+1, config) for i in range(len(rows))]
    part = when if when in SEASONS else season(when)
    group = [p.strip() for p in plain(config.get('group')).split('/') if p.strip()]
    group.sort(key=lambda p: not p.startswith('SERIE'))
    words = dict(group=' / '.join(group), round=round_words(plain(config.get('round_label')), len(rows)),
                 wish='BUON NATALE' if part == 'natale' else plain(config['our_team']),
                 promo=plain(config.get('promo_label') or 'PROMOZIONE'), playoff=plain(config.get('playoff_label') or 'SPAREGGIO'))
    draw = _condominio if config.get('special') == 'condominio' else _camino
    return draw(rows, ours, zones, words, format == 'Story 9:16', part)


def export(config, logo=None, format='Post 4:5', kind='png', hd=True):
    im = render(config, logo, format)
    if hd:                                                 # doubled, so WhatsApp and Instagram do not soften it
        im = im.resize((im.width*2, im.height*2), Image.Resampling.NEAREST)
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=93, subsampling=0) if kind == 'jpg' else im.save(out, 'PNG')
    return out.getvalue()
