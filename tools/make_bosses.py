"""Draw the characters of the "Locandina della sfida" and save them small (one pixel = one cell of the poster).

    python3 tools/make_bosses.py [sheet.png]     -> assets/boss/<team>.png, assets/boss/flamingo.png, assets/boss/bosses.json

Needs SciPy (only here: the app reads the PNGs). A character comes from the crest of the team: the corn of Flero, the
castle of Castel Mella, the rearing mustang, the lions of Lions 25, Leno and UMC, the rooster of Poncarale, the pirate...
bosses.json keeps, for each one: the way it looks ('R', 'L' or 'F' for a front view), its eyes in cells (lit by the app),
the colours of the team (light, dark), the colour of the eyes and the kind of ground light.
"""
import json, math, sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'assets'/'boss'
INK, WHITE = (14, 8, 24), (250, 246, 255)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16
CREAM = (255, 236, 190)


def outline(im, color=INK, grow=1, skip=None):
    """The sprite with a one-cell dark edge (the canvas grows by a cell on each side)."""
    a = np.pad(np.array(im), ((grow, grow), (grow, grow), (0, 0)))
    solid = a[..., 3] > 0
    base = solid & ~np.pad(skip, grow) if skip is not None else solid
    a[ndimage.binary_dilation(base, iterations=grow) & ~solid] = (*color, 255)
    return Image.fromarray(a)


def smooth(pts, n=6, closed=True):
    """Catmull-Rom through the points: soft curves out of a few control points."""
    q = list(pts)+(list(pts[:3]) if closed else [pts[-1], pts[-1]])
    if not closed:
        q = [pts[0]]+q
    out = []
    for i in range(len(q)-3):
        p0, p1, p2, p3 = q[i:i+4]
        for k in range(n):
            t = k/n
            out.append(tuple(.5*((2*p1[j])+(-p0[j]+p2[j])*t+(2*p0[j]-5*p1[j]+4*p2[j]-p3[j])*t*t
                                 + (-p0[j]+3*p1[j]-3*p2[j]+p3[j])*t*t*t) for j in (0, 1)))
    return out


class Pen:
    """Draws at 4x and reduces to cells, snapping to the palette it used."""
    S = 4

    def __init__(self, w, h, k=1., ox=0, oy=0):
        self.w, self.h, self.k, self.ox, self.oy = round(w*k), round(h*k), k, ox, oy
        self.im = Image.new('RGBA', (self.w*self.S, self.h*self.S)); self.d = ImageDraw.Draw(self.im)
        self.pal = []

    def c(self, color):
        if color not in self.pal: self.pal.append(color)
        return (*color, 255)

    def P(self, pts): return [((x+self.ox)*self.S*self.k, (y+self.oy)*self.S*self.k) for x, y in pts]
    def cells(self, pts, pad=1): return [((x+self.ox)*self.k+pad, (y+self.oy)*self.k+pad) for x, y in pts]
    def poly(self, pts, c, soft=True): self.d.polygon(self.P(smooth(pts) if soft else pts), fill=self.c(c))
    def oval(self, x0, y0, x1, y1, c): self.d.ellipse(self.P([(x0, y0), (x1, y1)]), fill=self.c(c))

    def line(self, pts, c, w, soft=True):
        q = self.P(smooth(pts, 8, closed=False) if soft and len(pts) > 2 else pts)
        self.d.line(q, fill=self.c(c), width=max(2, round(w*self.S*self.k)), joint='curve')
        r = max(1, round(w*self.S*self.k/2))
        for x, y in (q[0], q[-1]): self.d.ellipse((x-r, y-r, x+r, y+r), fill=self.c(c))

    def lock(self, root, tip, width, c, bend=0.):
        """A tapering lock (mane, feather) from root to tip, bowed sideways by bend."""
        (x0, y0), (x1, y1) = root, tip
        dx, dy = x1-x0, y1-y0; ln = math.hypot(dx, dy) or 1; nx, ny = -dy/ln, dx/ln
        mid = (x0+dx*.5+nx*bend, y0+dy*.5+ny*bend)
        self.poly([(x0+nx*width/2, y0+ny*width/2), (mid[0]+nx*width/3, mid[1]+ny*width/3), (x1, y1),
                   (mid[0]-nx*width/3, mid[1]-ny*width/3), (x0-nx*width/2, y0-ny*width/2)], c)

    def cellsprite(self, shade=None, no_edge=()):
        """Reduce, snap to the palette, dither the shadows given as {colour: darker colour}, add the edge."""
        a = np.array(self.im.resize((self.w, self.h), Image.Resampling.BOX))
        al = a[..., 3] > 118
        pal = np.array(self.pal, np.float32)
        idx = np.argmin(((a[..., :3].astype(np.float32)[:, :, None]-pal[None, None])**2).sum(-1), -1)
        a[..., :3] = pal[idx].astype(np.uint8); a[..., 3] = al*255
        if shade:
            yy, xx = np.mgrid[0:self.h, 0:self.w]
            ys = np.nonzero(al)[0]; top, bot = ys.min(), ys.max()
            t = np.clip((yy-top)/(bot-top)*1.15-.35, 0, 1)
            for light, dark in shade.items():
                m = al & (idx == self.pal.index(light)) & (BAYER[yy % 4, xx % 4] < t*.75)
                a[m, :3] = dark
        a[~al] = 0
        skip = np.isin(idx, [self.pal.index(c) for c in no_edge if c in self.pal]) & al
        return outline(Image.fromarray(a), skip=skip)


# --- the balls (Caste United, Ardens, Verolan, Galba) ------------------------------------------------------
def pentagon(cx, cy, r, rot):
    return [(cx+r*math.cos(rot+k*2*math.pi/5), cy+r*math.sin(rot+k*2*math.pi/5)) for k in range(5)]


def football(R, panel, shade, spot, seam, rot=.25, amount=.62):
    S = 2*R+5; c = S/2
    yy, xx = np.mgrid[0:S, 0:S]
    inside = (xx-c+.5)**2+(yy-c+.5)**2 <= R*R
    t = np.clip(((xx-c)+(yy-c))/(2*R)+.45, 0, 1)
    dark = BAYER[yy % 4, xx % 4] < t*amount
    a = np.zeros((S, S, 4), np.uint8)
    a[inside & ~dark] = (*panel, 255); a[inside & dark] = (*shade, 255)
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    centre = pentagon(c, c+R*.18, R*.3, rot-math.pi/2)
    d.polygon(centre, fill=(*spot, 255))
    for k in range(5):
        ang = rot-math.pi/2+k*2*math.pi/5
        d.polygon(pentagon(c+R*.82*math.cos(ang), c+R*.18+R*.82*math.sin(ang), R*.3, ang+math.pi), fill=(*spot, 255))
        d.line((*centre[k], c+R*.55*math.cos(ang), c+R*.18+R*.55*math.sin(ang)), fill=(*seam, 255))
    m = np.array(im); m[~inside] = 0
    im = Image.fromarray(m); d = ImageDraw.Draw(im)
    eyes = []
    for ex, side in ((round(c-R*.36), -1), (round(c+R*.36), 1)):
        ey = round(c-R*.3)
        d.polygon([(ex+side*5, ey-3), (ex-side*3, ey), (ex-side*3, ey+3), (ex+side*4, ey+3), (ex+side*5, ey)], fill=(*INK, 255))
        X, Y = ex+1.5, ey+1.5                             # +1: the outline's margin, +.5: the middle of the cell
        eyes.append([(X+side*3.25, Y-1.5), (X-side*2.25, Y+1), (X-side*2, Y+2.25), (X+side*2.75, Y+1.5)])
    return outline(im), eyes


def laurel_ball(R):
    """Galba, an emperor's name: their black and white ball with a golden laurel crown."""
    ball, eyes = football(R, (246, 246, 250), (176, 178, 196), (26, 24, 34), (70, 66, 84), amount=.8)
    gold, light, dark = (236, 180, 40), (255, 226, 120), (150, 98, 16)
    up = 9
    im = Image.new('RGBA', (ball.width+10, ball.height+up)); im.alpha_composite(ball, (5, up))
    cx, cy = 5+ball.width/2, up+ball.height/2
    leaves = Image.new('RGBA', im.size); d = ImageDraw.Draw(leaves)
    for side in (-1, 1):
        for k in range(9):
            ang = math.radians(4+k*10.5)                  # from the side up to the middle of the forehead
            x, y = cx+side*math.cos(ang)*(R+1), cy-math.sin(ang)*(R+1)*.98
            for out, c in ((1, gold), (-1, light if k % 2 else gold)):
                tx = x+side*math.cos(ang+.95*1)*0-side*math.sin(ang)*5+side*math.cos(ang)*3.2*out
                ty = y-math.cos(ang)*5-math.sin(ang)*3.2*out
                mx, my = (x+tx)/2, (y+ty)/2; nx, ny = -(ty-y)*.22, (tx-x)*.22
                d.polygon([(x, y), (mx+nx, my+ny), (tx, ty), (mx-nx, my-ny)], fill=(*c, 255))
                d.point((round(mx), round(my)), fill=(*dark, 255))
    im.alpha_composite(outline(leaves).crop((1, 1, leaves.width+1, leaves.height+1)))
    return im, [[(x+5, y+up) for x, y in e] for e in eyes]


# --- Castel Mella: the castle ------------------------------------------------------------------------------
def castle(snow=False):
    BLUE, LBLUE, NAVY = (0, 72, 120), (60, 130, 196), (0, 34, 66)
    ST, ST2, MOR, HI = (222, 226, 238), (176, 186, 210), (128, 138, 168), (244, 246, 252)
    TOP = (252, 252, 255) if snow else HI
    WARM, WARM2, GOLD = (255, 206, 90), (255, 140, 40), (255, 222, 110)
    W, H, M = 74, 62, 2; B = H-7
    im = Image.new('RGBA', (W, H)); yy, xx = np.mgrid[0:H, 0:W]

    def stone(im, mask, x0, x1, kind):
        a = np.array(im); u = np.clip((xx-x0)/max(1, x1-x0), 0, 1)
        lit = {'round': 1.05-np.abs(u-.3)*1.5-np.clip(u-.6, 0, 1)*1.2, 'recess': .3-u*.15, 'flat': .8-u*.35}[kind]
        row = yy//3; col = (xx+(row % 2)*3)//6
        lit = lit-(yy/H)*.2+((np.sin(row*91.7+col*47.3)*9871.3) % 1-.5)*.3
        c = np.where((lit > .72)[..., None], HI, np.where((lit > .38)[..., None], ST, ST2))
        c = np.where(((yy % 3 == 2) | ((((xx+(row % 2)*3) % 6) == 0) & (yy % 3 != 2)))[..., None], MOR, c)
        if kind == 'recess': c = c*.86
        a[mask, :3] = c[mask].astype(np.uint8); a[mask, 3] = 255
        return Image.fromarray(a)

    T, TT, K0, K1, KT = [(M, M+17), (W-M-18, W-M-1)], 15, 22, 51, 22
    im = stone(im, (xx >= T[0][1]) & (xx <= T[1][0]) & (yy >= 32) & (yy <= B), T[0][1], T[1][0], 'recess')
    im = stone(im, (xx >= K0) & (xx <= K1) & (yy >= KT) & (yy <= B), K0, K1, 'flat')
    for x0, x1 in T: im = stone(im, (xx >= x0) & (xx <= x1) & (yy >= TT) & (yy <= B), x0, x1, 'round')
    d = ImageDraw.Draw(im); f = lambda c: (*c, 255)
    for x in [*range(T[0][1]+1, K0, 3), *range(K1+1, T[1][0], 3)]:
        d.rectangle((x, 30, x+1, 31), fill=f(ST2)); d.line((x, 29, x+1, 29), fill=f(TOP))
    d.line((T[0][1], 32, T[1][0], 32), fill=f(TOP))
    for x in range(K0, K1, 5):
        d.rectangle((x, KT-3, x+2, KT-1), fill=f(ST)); d.line((x+2, KT-3, x+2, KT-1), fill=f(ST2))
        d.line((x-1, KT-4, x+3, KT-4), fill=f(TOP))
        if snow: d.line((x, KT-5, x+1, KT-5), fill=f(TOP))
    d.line((K0, KT, K1, KT), fill=f(TOP))
    for x0, x1 in T:
        cx = (x0+x1)//2
        d.rectangle((x0-1, TT-2, x1+1, TT+1), fill=f(ST2))
        for x in range(x0, x1+1, 3): d.rectangle((x, TT+1, x+1, TT+2), fill=f(MOR))
        d.polygon([(x0-2, TT-2), (cx, TT-15), (x1+2, TT-2)], fill=f(BLUE))
        for y in range(TT-14, TT-2):
            hw = (y-(TT-15))/13*((x1-x0)/2+2)
            for x in range(int(cx+hw*.15), int(cx+hw)+1):
                if BAYER[y % 4, x % 4] < .5+(x-cx)/max(1, hw)*.5: d.point((x, y), fill=f(NAVY))
            for x in range(int(cx-hw), int(cx-hw*.55)):
                if BAYER[y % 4, x % 4] < .35: d.point((x, y), fill=f(LBLUE))
        if snow:
            d.polygon([(cx-4, TT-9), (cx, TT-15), (cx+4, TT-9), (cx+3, TT-8), (cx+1, TT-9), (cx-1, TT-7), (cx-3, TT-9)], fill=f(TOP))
            d.rectangle((x0-2, TT-3, x1+2, TT-2), fill=f(TOP))
        d.line((cx, TT-17, cx, TT-16), fill=f(GOLD))
        for wy in (TT+6, TT+22):
            d.rectangle((cx-1, wy, cx, wy+4), fill=f(WARM)); d.point((cx, wy+4), fill=f(WARM2)); d.line((cx-1, wy-1, cx, wy-1), fill=f(INK))
        b0 = cx+3 if x0 < W//2 else cx-7
        d.rectangle((b0, TT+4, b0+4, TT+15), fill=f(BLUE)); d.polygon([(b0, TT+15), (b0+4, TT+15), (b0+2, TT+18)], fill=f(BLUE))
        d.line((b0+2, TT+4, b0+2, TT+16), fill=f(WHITE)); d.line((b0-1, TT+3, b0+5, TT+3), fill=f(GOLD))
    eyes = []
    for (x0, y0, x1, y1), side in (((26, 26, 33, 34), 1), ((40, 26, 47, 34), -1)):
        d.rectangle((x0, y0+2, x1, y1), fill=f(WARM)); d.line((x0+1, y0+1, x1-1, y0+1), fill=f(WARM)); d.line((x0+2, y0, x1-2, y0), fill=f(WARM))
        d.rectangle((x0, y1-1, x1, y1), fill=f(WARM2)); d.rectangle((x1-3, y1-4, x1-1, y1-2), fill=f(INK))
        ly = (y0-2, y0+1) if side > 0 else (y0+1, y0-2)
        d.line((x0-1, ly[0], x1+1, ly[1]), fill=f(NAVY), width=2); d.line((x0-1, y1+1, x1+1, y1+1), fill=f(TOP))
        eyes.append([(x0+1, y0+3), (x1+2, y0+3), (x1+2, y1+2), (x0+1, y1+2)])
    g0, g1, gy = 30, 43, 39
    d.rectangle((g0, gy+3, g1, B), fill=f(INK)); d.ellipse((g0, gy, g1, gy+7), fill=f(INK)); d.arc((g0-1, gy-1, g1+1, gy+8), 180, 360, fill=f(ST2))
    for x in range(g0+1, g1, 3): d.polygon([(x, gy+3), (x+2, gy+3), (x+1, gy+7)], fill=f(ST))
    d.polygon([(g0, B+1), (g1, B+1), (g1+2, H-1), (g0-2, H-1)], fill=(122, 76, 40, 255))
    for y in range(B+2, H-1, 2): d.line((g0-(y-B)//3, y, g1+(y-B)//3, y), fill=(86, 52, 26, 255))
    for x in range(g0+2, g1-1, 3): d.polygon([(x, B+1), (x+2, B+1), (x+1, B-2)], fill=f(ST))
    for ax, bx in ((g0-1, g0-2), (g1+1, g1+2)):
        for k in range(9): d.point((round(ax+(bx-ax)*k/8), round(gy+4+(H-2-gy-4)*k/8)), fill=(70, 74, 90, 255))
    return outline(im), eyes


# --- United Flero: the corn ----------------------------------------------------------------------------------
def corn(h):
    KER = np.array([(70, 40, 8), (120, 76, 14), (176, 120, 22), (222, 168, 40), (250, 208, 90), (255, 236, 160)], np.uint8)
    LEAF = [(22, 50, 22), (38, 82, 30), (62, 118, 40), (96, 150, 52)]
    w = max(9, round(h*.38)) | 1; W, H = w+20, h+10; cx = W//2
    img = np.zeros((H, W, 4), np.uint8); body = np.zeros((H, W), bool); half = np.zeros(H)
    for y in range(h):
        t = y/h
        hw = w/2*(math.sqrt(t/.14)*.88 if t < .14 else .88+.12*math.sin((t-.14)/.56*math.pi/2) if t < .7 else 1-(t-.7)/.3*.3)
        half[y+2] = hw; body[y+2, int(round(cx-hw)):int(round(cx+hw))+1] = True
    yy, xx = np.mgrid[0:H, 0:W]; ky = (yy-2) % 3; kx = (xx+((yy-2)//3 % 2)+3) % 3
    u = np.clip((xx-cx)/np.maximum(half[:, None], .5), -1, 1)
    lv = (np.sqrt(np.clip(1-u*u, 0, 1))*.75-u*.25)*np.clip(1-np.abs((yy-2)/h-.35)*.6, .6, 1)
    lv = np.where((ky == 2) | (kx == 2), lv*.45, lv+np.where((ky == 0) & (kx == 0), .18, 0))
    img[body, :3] = KER[np.clip((lv*5).round().astype(int), 0, 5)[body]]; img[body, 3] = 255
    im = Image.fromarray(img); d = ImageDraw.Draw(im); by = h+7
    for side, ty, reach in ((-1, .30, w/2+8), (1, .26, w/2+9), (-1, .48, w/2+6), (1, .5, w/2+6)):
        tip, mid = (cx+side*reach, 2+h*ty), (cx+side*(w/2+3), 2+h*(ty+.3))
        d.polygon([(cx+side, by), mid, tip, (cx+side*(w/2-1), 2+h*(ty+.38)), (cx+side*2, h*.9)], fill=(*LEAF[1], 255))
        d.line([(cx+side*2, by-1), mid, tip], fill=(*LEAF[2], 255))
    for side in (-1, 1):
        d.polygon([(cx, by), (cx+side*(w/2+2), 2+h*.72), (cx+side*(w/2-1), 2+h*.6), (cx+side*2, 2+h*.8), (cx+side, by)], fill=(*LEAF[2], 255))
        d.line([(cx+side, by-1), (cx+side*(w/2), 2+h*.66)], fill=(*LEAF[3], 255))
    d.rectangle((cx-1, h+6, cx+1, h+9), fill=(*LEAF[0], 255))
    ey, eyes = 2+round(h*.26), []
    for side in (-1, 1):
        ex = cx+side*(round(w*.2)+1)
        d.polygon([(ex+side*4, ey-3), (ex-side*2, ey), (ex-side*2, ey+3), (ex+side*3, ey+3), (ex+side*4, ey)], fill=(*INK, 255))
        X, Y = ex+1.5, ey+1.5
        eyes.append([(X+side*2.75, Y-1.4), (X-side*1.5, Y+.9), (X-side*1.4, Y+2.1), (X+side*2.4, Y+1.4)])
    my = ey+round(h*.17)                                  # an angry mouth
    d.polygon([(cx-5, my+2), (cx-2, my), (cx+2, my), (cx+5, my+2), (cx+3, my+3), (cx-3, my+3)], fill=(*INK, 255))
    for x in (cx-2, cx, cx+2): d.point((x, my+1), fill=(*WHITE, 255))
    return outline(im), eyes


# --- the lion heads (Lions 25 in blue, UMC in red with the crown) --------------------------------------------
def lion(k, mane, crown=False):
    MD, MM, ML, MH = mane
    GL, GM, GD = (255, 232, 120), (236, 186, 46), (176, 120, 24)
    MOUTH, TONGUE, TOOTH = (90, 10, 30), (200, 50, 80), (250, 246, 236)
    up = 14 if crown else 6
    p = Pen(80, 70+up, k, oy=up)
    cx, cy = 40, 30
    p.oval(18, 6, 52, 52, MD)
    for pts, c in (([(34, 12), (30, -4), (24, 2), (18, 10), (30, 16)], MM), ([(40, 10), (40, -5), (33, 0), (31, 12)], ML),
                   ([(46, 10), (50, -2), (42, 0), (38, 10)], MM), ([(36, 10), (35, 0), (31, 6)], MH)):
        p.poly(pts, c, soft=False)
    locks = []
    for i in range(15):
        ang = math.pi-math.radians(-80+i*15.5); ln = 27+5*math.sin(i*1.9)-(7 if i >= 12 else 0)
        tx, ty = cx+math.cos(ang)*ln-10, cy-math.sin(ang)*ln*.95
        b1 = (cx+math.cos(ang-.5)*16, cy-math.sin(ang-.5)*16); b2 = (cx+math.cos(ang+.5)*16, cy-math.sin(ang+.5)*16)
        locks.append((b1, ((b1[0]+tx)/2-3, (b1[1]+ty)/2), (tx, ty), ((b2[0]+tx)/2-1, (b2[1]+ty)/2+2), b2))
    for i, q in enumerate(locks): p.poly(q, MM if i % 2 else MD, soft=False)
    mix = lambda a, b, t: (a[0]*t+b[0]*(1-t), a[1]*t+b[1]*(1-t))
    for b1, m, t, n, b2 in locks:
        r = mix(b1, b2, .5)
        p.poly([r, mix(m, b1, .7), mix(t, m, .8), mix(n, b2, .8)], ML, soft=False)
        p.line([r, mix(m, n, .6), mix(t, m, .85)], MH, .5, soft=False)
    p.poly([(36, 10), (44, 8), (52, 11), (58, 16), (66, 19), (71, 22), (71, 27), (66, 28), (56, 29), (46, 33), (40, 41), (34, 37), (32, 24)], GM, soft=False)
    p.poly([(37, 12), (38, 5), (44, 6), (45, 11)], GM, soft=False); p.poly([(39, 10), (40, 7), (43, 8), (43, 10)], GD, soft=False)
    p.poly([(40, 41), (47, 38), (58, 41), (65, 44), (64, 48), (56, 50), (46, 50), (40, 47)], GM, soft=False)
    p.poly([(61, 29), (56, 29), (46, 33), (42, 39), (47, 38), (58, 41), (60, 41.5)], MOUTH, soft=False)
    p.poly([(48, 38.5), (57, 40.5), (59, 41), (54, 37)], TONGUE, soft=False)
    for tri in ([(66, 27.5), (62, 28), (64, 35)], [(57, 29), (53, 30), (55, 36)], [(59, 42), (63, 43.5), (61, 36)], [(50, 39), (54, 40), (52, 34)]):
        p.poly(tri, TOOTH, soft=False)
    p.line([(61, 29), (56, 29), (47, 33)], TOOTH, .7, soft=False)
    p.poly([(44, 9), (52, 11), (58, 16), (52, 15), (44, 13)], GL, soft=False); p.poly([(58, 17), (66, 20), (70, 22), (62, 22)], GL, soft=False)
    p.poly([(36, 30), (46, 31), (40, 40), (34, 37)], GD, soft=False); p.poly([(46, 48), (56, 50), (64, 48), (56, 47)], GD, soft=False)
    for a, b in (((55, 17), (59, 20)), ((58, 16), (62, 19)), ((61, 17), (64, 20))): p.line([a, b], GD, .8, soft=False)
    p.poly([(68, 19), (72, 21), (72, 25), (69, 24)], INK, soft=False)
    p.line([(44, 15), (50, 16), (56, 19)], INK, 1.5, soft=False); p.line([(48, 25), (54, 26), (58, 27)], GD, .9, soft=False)
    eye = [(48, 18), (55, 20), (54, 22), (48, 21)]
    p.poly(eye, CREAM, soft=False)
    if crown:                                             # the city's crown of their crest, on the brow
        g, hi, dk = (222, 164, 44), (255, 224, 130), (140, 88, 16)
        base = [(29, 5), (52, 9)]
        for i in range(5):
            t = i/4; x, y = 29+23*t, 5+4*t
            p.poly([(x-3.4, y+1), (x-2.6, y-8.5), (x+2.6, y-7.6), (x+3.4, y+1.6)], g, soft=False)
            p.poly([(x-3.4, y+1), (x-2.6, y-8.5), (x-1, y-8.2), (x-1.4, y+1)], hi, soft=False)
            p.poly([(x-3.2, y-10.6), (x-1.6, y-10.4), (x-1.6, y-8), (x-3.2, y-8.2)], g, soft=False)
            p.poly([(x+1.6, y-9.8), (x+3.2, y-9.6), (x+3.2, y-7.2), (x+1.6, y-7.4)], g, soft=False)
            p.poly([(x-.9, y-5), (x+.9, y-4.8), (x+.9, y-1), (x-.9, y-1.2)], INK, soft=False)
        p.poly([(25, 4), (56, 9.4), (55.4, 13), (24.6, 8)], g, soft=False)
        p.poly([(25, 4), (56, 9.4), (55.8, 10.6), (24.9, 5.3)], hi, soft=False)
        for i in range(6):
            x, y = 28+i*5.2, 7+i*.9
            p.oval(x-1.2, y-1, x+1.2, y+1.4, (206, 34, 52) if i % 2 else (52, 96, 190))
    return p.cellsprite({MM: MD, ML: MM}), [p.cells(eye)]


# --- Sporting Leno: the rampant lion of the crest itself, in cells ---------------------------------------------
def rampant(rows):
    """The golden lion cut out of the crest (as our flamingo is cut out of ours), reduced to cells, facing right."""
    im = Image.open(ROOT/'assets'/'stemmi'/'sporting_leno.png').convert('RGBA')
    a = np.asarray(im).astype(np.float32); h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    disc = np.hypot((xx-w*.502)/w, (yy-h*.498)/h) < .262
    beast = disc & ((r-b > 8) | (a[..., :3].max(-1) < 92))                         # gold, its dark lines and the navy mane
    lab, n = ndimage.label(beast); sizes = ndimage.sum(beast, lab, range(1, n+1))
    solid = ndimage.binary_closing(lab == int(np.argmax(sizes))+1, iterations=2)
    ys, xs = np.nonzero(solid); box = (xs.min()-2, ys.min()-2, xs.max()+3, ys.max()+3)
    k = rows/(box[3]-box[1]); size = (round((box[2]-box[0])*k), rows)
    cov = np.asarray(Image.fromarray((solid*255).astype(np.uint8)).crop(box).resize(size, Image.Resampling.BOX)) > 100
    lum = np.where(r-b > 8, r*.5+g*.4+b*.1, 20)*solid
    tone = np.asarray(Image.fromarray(lum.clip(0, 255).astype(np.uint8)).crop(box).resize(size, Image.Resampling.BOX)).astype(np.float32)
    pal = np.array([(16, 36, 66), (112, 66, 14), (190, 128, 26), (240, 190, 46), (255, 230, 120)], np.uint8)
    lv = sum((tone > v).astype(int) for v in (44, 84, 124, 168))
    out = np.zeros((*cov.shape, 4), np.uint8); out[cov, :3] = pal[lv[cov]]; out[cov, 3] = 255
    X = lambda u, v: (size[0]-((w*(.2+.6*u/800))-box[0])*k+1, ((h*(.2+.6*v/800))-box[1])*k+1)   # crest -> mirrored cells
    eye = [X(368, 112), X(338, 122), X(342, 134), X(366, 128)]
    return outline(Image.fromarray(out).transpose(Image.Transpose.FLIP_LEFT_RIGHT)), [eye]


# --- FC Mustangs: the rearing horse ---------------------------------------------------------------------------
def mustang(k):
    HL, HM, HD = (228, 225, 220), (188, 184, 182), (132, 128, 132)
    MB, MK, MH = (18, 16, 24), (46, 42, 58), (110, 104, 128)
    NOS, MOUTH, TOOTH, EYE, STEAM = (34, 26, 32), (80, 18, 32), (252, 248, 238), (255, 214, 40), (236, 232, 244)
    p = Pen(94, 92, k, ox=1, oy=5)
    p.line([(23, 58), (20, 69), (15, 76), (17, 84)], HD, 5.2); p.line([(49, 37), (55, 45), (61, 44), (62, 51)], HD, 4.4)
    for i, (t, b) in enumerate((((2, 78), 8), ((-1, 66), -7), ((4, 86), 5))): p.lock((18, 52), t, 10-i*2, MB if i != 1 else MK, b)
    p.line([(17, 54), (10, 62), (4, 76)], MH, .9)
    p.poly([(13, 57), (15, 47), (24, 40), (36, 31), (47, 24), (55, 27), (58, 36), (52, 44), (41, 53), (31, 61), (21, 64)], HM)
    p.poly([(18, 49), (26, 43), (38, 34), (47, 28), (50, 30), (40, 38), (28, 47), (20, 53)], HL)
    p.poly([(30, 58), (40, 50), (50, 42), (54, 38), (52, 44), (42, 54), (32, 61)], HD)
    p.line([(26, 56), (31, 66), (28, 74), (30, 84)], HM, 6); p.line([(29, 72), (30, 82)], HD, 2.2)
    p.poly([(40, 33), (44, 20), (50, 10), (56, 6), (62, 11), (61, 23), (57, 35), (48, 38)], HM)
    p.poly([(45, 20), (50, 11), (56, 7), (58, 9), (52, 14), (47, 24)], HL)
    p.poly([(54, 6), (60, 3), (64, 6), (69, 13), (73, 19), (74, 23), (71, 26), (66, 25), (62, 22), (58, 17)], HM)
    p.poly([(60, 4), (64, 6), (69, 13), (72, 18), (69, 18), (65, 11), (61, 7)], HL); p.poly([(58, 14), (63, 15), (66, 21), (62, 22)], HD)
    p.poly([(55, 6), (52, -1), (58, 4)], HD, soft=False); p.poly([(58, 4), (57, -2), (61, 3)], HM, soft=False)
    roots = [(57, 5), (54, 8), (51, 12), (48, 17), (46, 22), (44, 27)]; tips = [(46, -3), (40, 1), (36, 6), (32, 12), (30, 19), (30, 26)]
    for i, (r, t) in enumerate(zip(roots, tips)):
        p.lock(r, t, 7.5-i*.3, MB if i % 2 else MK, 3 if i % 2 else -3); p.line([r, ((r[0]+t[0])/2, (r[1]+t[1])/2), t], MH, .6)
    p.lock((57, 4), (64, 9), 5, MB, -1)
    p.line([(52, 36), (59, 40), (65, 37), (68, 44)], HM, 4.8)
    for q, w in ((((66, 42), (68, 46)), 2.6), (((62, 51), (62, 53)), 2.6), (((17, 82), (18, 85)), 3), (((30, 83), (31, 86)), 3.4)): p.line(list(q), MK, w)
    p.oval(70.5, 18, 73.5, 21, NOS)
    p.poly([(74, 23.5), (68, 24.5), (66, 26), (70, 26.5), (73, 25.6)], MOUTH, soft=False)
    p.poly([(73, 23.8), (69.5, 24.4), (70, 25.2), (72.6, 24.8)], TOOTH, soft=False)
    p.line([(59, 7.5), (63, 8.5), (66, 11)], MB, 1.8, soft=False)
    eye = [(60, 9.5), (65, 11), (64.4, 12.6), (60, 11.4)]
    p.poly(eye, EYE, soft=False)
    for x, y, r in ((77.5, 21, 1.7), (81.5, 19, 2.3), (85, 16.5, 2.6)): p.oval(x-r, y-r, x+r, y+r, STEAM)
    for q in ([(24, 52), (28, 56), (30, 62)], [(46, 30), (48, 36)], [(36, 40), (40, 46)]): p.line(q, HD, .7)
    return p.cellsprite(no_edge=(STEAM,)), [p.cells(eye)]


# --- GSO Poncarale: the rooster on the ball -------------------------------------------------------------------
def rooster(k):
    Y, YH, YD = (250, 206, 30), (255, 238, 130), (196, 134, 12)
    B, BH, BD = (20, 84, 196), (84, 160, 250), (10, 40, 112)
    R, RH, RD = (226, 36, 40), (255, 110, 96), (140, 14, 30)
    BK, LEG, LEGD = (255, 170, 40), (244, 168, 36), (170, 100, 16)
    p = Pen(94, 104, k, ox=3, oy=5)
    # tail: long sickle feathers sweeping up and back
    base = (28, 50)
    tail = [((10, 6), 17, -13), ((0, 14), 16, -12), ((-1, 28), 15, -10), ((1, 42), 14, -8), ((5, 55), 13, -5), ((10, 65), 11, -2)]
    for i, (tip, w, bend) in enumerate(tail):
        p.lock((base[0]+4, base[1]-2+i*2), tip, w, (B, BD)[i % 2], -bend)
        mid = ((base[0]+4+tip[0])/2-bend*.28, (base[1]-2+i*2+tip[1])/2+bend*.2)
        p.line([(base[0], base[1]-2+i*2), mid, (tip[0]+1.5, tip[1]+2)], BH, 1.)
    p.lock((34, 46), (18, 16), 9, Y, 9); p.lock((34, 50), (8, 36), 8, Y, 8)
    # legs, on the ball
    for x, c in ((40, LEGD), (49, LEG)):
        p.line([(x, 70), (x+1, 80), (x-1, 87)], c, 3.2)
        for dx, dy in ((7, 1.5), (4, 3.4), (-5, 2)): p.line([(x-1, 86), (x-1+dx, 86+dy)], c, 2)
        p.line([(x, 81), (x-5, 79.5)], c, 1.6)
    p.poly([(33, 62), (44, 62), (45, 74), (38, 77), (33, 70)], YD); p.poly([(43, 62), (55, 60), (54, 72), (48, 77), (43, 71)], Y)
    # body: deep chest, blue
    body = [(24, 46), (34, 44), (46, 40), (58, 36), (66, 42), (68, 52), (62, 63), (50, 69), (37, 67), (27, 58)]
    p.poly(body, B)
    p.poly([(58, 40), (65, 44), (66, 53), (60, 62), (51, 67), (55, 58), (58, 49)], BH)
    # wing: layered feathers, yellow over dark blue
    p.poly([(27, 47), (40, 44), (52, 48), (53, 56), (44, 62), (31, 60), (22, 53)], BD)
    for i in range(5): p.lock((48-i*3.4, 48+i*.8), (21+i*2.2, 52+i*2.8), 6, (Y, YD)[i % 2], 2.4)
    p.poly([(38, 44), (50, 45), (54, 51), (48, 56), (38, 52)], B); p.line([(40, 47), (47, 48), (51, 52)], BH, 1)
    # hackle: the golden neck in pointed feathers falling over the chest
    p.poly([(49, 42), (52, 28), (56, 18), (64, 12), (72, 17), (72, 28), (71, 38), (66, 48), (56, 50)], Y)
    for i, (r, t) in enumerate((((54, 26), (44, 45)), ((56, 26), (49, 51)), ((60, 28), (55, 55)), ((64, 28), (61, 56)), ((68, 28), (67, 53)), ((70, 26), (72, 46)))):
        p.lock(r, t, 7.5, (Y, YH, YD)[i % 3], 1.5 if i < 3 else -1.5)
    p.line([(59, 20), (57, 30), (52, 40)], YH, 1.2)
    # head, comb, wattles, open beak
    p.poly([(56, 18), (59, 10), (66, 7), (73, 10), (75, 16), (72, 22), (64, 24), (58, 23)], Y)
    for x, y, r in ((57, 5.5, 4), (62, 1.5, 4.6), (67.5, 1, 4.6), (72.5, 4.5, 3.8)): p.oval(x-r*.8, y-r, x+r*.8, y+r, R)
    p.poly([(54, 9), (60, 4), (70, 3), (75, 8), (70, 10), (60, 11)], R)
    for x, y in ((61, .2), (66.6, -.4), (71.8, 3.4)): p.line([(x, y), (x+.6, y+3)], RH, 1., soft=False)
    p.poly([(74, 10), (82, 11), (88, 15.5), (80, 16), (74, 15)], BK, soft=False); p.poly([(74, 10), (82, 11), (86, 13.6), (76, 12.2)], YH, soft=False)
    p.poly([(74, 17), (80, 18.4), (84, 22), (77, 22), (72, 20)], LEGD, soft=False); p.poly([(74, 15), (80, 16), (79, 18.2), (74, 17.2)], (90, 10, 30), soft=False)
    p.poly([(69, 21), (75, 21), (77, 28), (74, 34), (69, 31), (67, 25)], R); p.line([(73, 23), (74.5, 29)], RH, 1., soft=False)
    p.poly([(60, 13), (66, 11), (71, 13), (71, 18), (66, 20), (61, 18)], RD)                # the red cheek around the eye
    p.line([(61, 9.6), (67, 11), (73, 14.4)], INK, 1.9, soft=False)
    eye = [(63.4, 13), (70.6, 15), (69.4, 17.6), (64, 16.4)]
    p.poly(eye, CREAM, soft=False)
    bird = p.cellsprite({B: BD, Y: YD})
    # the ball under its feet
    ball, _ = football(round(11*k), (246, 246, 250), (176, 178, 196), (26, 24, 34), (70, 66, 84), rot=.7, amount=.8)
    clean = np.array(ball); im = Image.new('RGBA', (bird.width, bird.height+round(12*k)))
    fx, fy = (44+3)*k, (88+5)*k
    ball = plain_ball(round(12*k))
    im.alpha_composite(ball, (round(fx-ball.width/2), round(fy-2*k))); im.alpha_composite(bird)
    return im, [p.cells(eye)]


def plain_ball(R):
    """A football without a face."""
    S = 2*R+3; c = S/2; yy, xx = np.mgrid[0:S, 0:S]
    inside = (xx-c+.5)**2+(yy-c+.5)**2 <= R*R
    dark = BAYER[yy % 4, xx % 4] < np.clip(((xx-c)+(yy-c))/(2*R)+.45, 0, 1)*.8
    a = np.zeros((S, S, 4), np.uint8); a[inside] = (246, 246, 250, 255); a[inside & dark] = (176, 178, 196, 255)
    im = Image.fromarray(a); d = ImageDraw.Draw(im); ctr = pentagon(c, c, R*.36, -1.3)
    d.polygon(ctr, fill=(26, 24, 34, 255))
    for i in range(5):
        ang = -1.3+i*2*math.pi/5
        d.polygon(pentagon(c+R*.92*math.cos(ang), c+R*.92*math.sin(ang), R*.36, ang+math.pi), fill=(26, 24, 34, 255))
        d.line((*ctr[i], c+R*.6*math.cos(ang), c+R*.6*math.sin(ang)), fill=(70, 66, 84, 255))
    m = np.array(im); m[~inside] = 0
    return outline(Image.fromarray(m))


# --- Pirati: the skull with the hat and the crossed swords ------------------------------------------------------
def pirate(k):
    BONE, BH, BS, BD = (232, 226, 214), (255, 252, 244), (178, 168, 164), (112, 98, 104)
    HAT, HL, HD = (112, 20, 40), (178, 48, 66), (58, 8, 24)
    ST, STH, STD, GOLD, GL = (190, 200, 214), (246, 250, 255), (110, 118, 140), (232, 176, 50), (255, 226, 130)
    p = Pen(96, 92, k, ox=0, oy=2)
    for s in (-1, 1):                                                             # crossed swords behind
        X = lambda x: 48+s*x
        q = [(X(-30), 84), (X(-6), 58), (X(18), 32), (X(40), 4)]
        p.line(q, STD, 6.4); p.line([(x-.8, y-.8) for x, y in q], ST, 4.6); p.line([(x-1.4*s, y-1.4) for x, y in q], STH, 1.3)
        p.line([(X(-22), 86), (X(-34), 75)], GOLD, 3.6, soft=False); p.line([(X(-30), 82), (X(-37), 89)], HD, 4.4, soft=False)
        p.oval(X(-38)-2.8, 87.6, X(-38)+2.8, 93, GOLD); p.line([(X(-23), 85), (X(-33), 76)], GL, 1., soft=False)
    # skull: cranium, cheekbones, upper jaw; then the dropped lower jaw
    p.poly([(26, 38), (28, 26), (48, 22), (68, 26), (70, 38), (70, 48), (65, 55), (61, 58), (60, 66), (48, 69), (36, 66), (35, 58), (31, 55), (26, 48)], BONE)
    p.poly([(27, 40), (30, 30), (44, 30), (36, 40), (33, 52), (28, 49)], BH)
    p.poly([(69, 38), (70, 48), (65, 55), (61, 58), (60, 66), (54, 68), (57, 58), (64, 50)], BS)
    p.poly([(35, 66), (36, 76), (40, 83), (48, 85), (56, 83), (60, 76), (61, 66), (57, 72), (48, 74), (39, 72)], BONE)
    p.poly([(55, 74), (60, 70), (59, 77), (55, 83), (49, 85), (53, 80)], BS)
    p.poly([(38, 66), (48, 68.5), (58, 66), (56.5, 73), (48, 76), (39.5, 73)], INK, soft=False)
    for i in range(6):                                                            # teeth
        x = 39.4+i*2.95; y = 65.4+(1.5-abs(i-2.5)*.55)
        p.poly([(x, y-2), (x+2.3, y-2), (x+2.1, y+3), (x+.2, y+3)], BH, soft=False)
        if 0 < i < 5: p.poly([(x+.3, y+6.4), (x+2.1, y+6.4), (x+2.3, y+10), (x+.1, y+10)], BONE, soft=False)
    p.poly([(48, 50), (51.6, 58), (49, 57.4), (48, 59), (47, 57.4), (44.4, 58)], INK, soft=False)
    eyes = []
    for s in (-1, 1):
        X = lambda x: 48+s*x
        p.poly([(X(4), 45), (X(9), 42), (X(17), 41), (X(19), 46), (X(16), 52), (X(9), 52.5), (X(4.6), 49)], INK)
        p.line([(X(20), 36), (X(12), 40), (X(3.4), 45)], BD, 2.6, soft=False)       # angry brow
        eyes.append([(X(15.8), 45), (X(7), 47.8), (X(8), 50), (X(14.8), 48.8)])
        p.line([(X(18), 55), (X(13), 57.6)], BD, 1.1, soft=False)
    p.line([(56, 27), (59, 33), (57, 37)], BD, .9, soft=False)                     # a crack
    # tricorne: brim curling up at the sides, crown, gold trim, crossed bones
    p.poly([(48, 31), (30, 32.5), (14, 30), (5, 21), (4, 13), (13, 17), (25, 16), (31, 5), (48, 0), (65, 5), (71, 16), (83, 17), (92, 13), (91, 21), (82, 30), (66, 32.5)], HAT)
    p.poly([(31, 6), (47, 1), (44, 9), (34, 17), (24, 20), (12, 19), (24, 16.5)], HL)
    p.poly([(66, 9), (71, 17), (84, 18.5), (90, 20), (82, 29), (68, 31), (74, 24)], HD)
    p.line([(4.5, 14), (7, 22), (15, 29), (30, 31.4), (48, 30), (66, 31.4), (81, 29), (89, 22), (91.5, 14)], GOLD, 1.9)
    p.line([(40, 21), (56, 11)], BONE, 2., soft=False); p.line([(40, 11), (56, 21)], BONE, 2., soft=False)
    for x, y in ((40, 21), (56, 11), (40, 11), (56, 21)): p.oval(x-2, y-2, x+2, y+2, BONE)
    p.oval(43.4, 10, 52.6, 19, BH); p.poly([(45.6, 18), (50.4, 18), (50, 21.4), (46, 21.4)], BH, soft=False)
    for x in (46, 50): p.oval(x-1.3, 13, x+1.3, 15.8, INK)
    # gold earring
    p.d.ellipse(p.P([(22, 50), (28, 57)]), outline=p.c(GOLD), width=round(1.4*p.S*k))
    return p.cellsprite({BONE: BS}), [p.cells(e) for e in eyes]


# --- our flamingo -----------------------------------------------------------------------------------------------
def flamingo_mask(height=900):
    im = np.asarray(Image.open(ROOT/'assets'/'flamingos_logo.jpg').convert('RGB')).astype(np.float32)
    pink = np.clip(((im[..., 0]-im[..., 1])-60)/60, 0, 1)*(im[..., 0] > 120)
    region = np.zeros_like(pink); region[320:735, 690:1030] = 1; pink *= region
    lab, n = ndimage.label(pink > .5); sizes = ndimage.sum(pink > .5, lab, range(1, n+1)); main = int(np.argmax(sizes))+1
    ys, xs = np.nonzero(lab == main); keep = lab == main
    for i, (cy, cx) in enumerate(ndimage.center_of_mass(pink > .5, lab, range(1, n+1))):
        if i+1 != main and sizes[i] > 20 and ys.min()-30 < cy < ys.max()+10 and xs.min()-30 < cx < xs.max()+260 \
                and not (cy > ys.max()-160 and cx > xs.mean()+60):
            keep |= lab == i+1
    head = np.zeros_like(keep); head[ys.min()-10:ys.min()+70, xs.min()-30:xs.min()+70] = True
    keep |= ndimage.binary_closing(keep, iterations=5) & head
    soft = np.maximum(pink, keep*1.)*ndimage.binary_dilation(keep, iterations=2)
    ys, xs = np.nonzero(soft > .3); crop = soft[ys.min()-4:ys.max()+5, xs.min()-4:xs.max()+5]
    m = Image.fromarray((crop*255).astype(np.uint8)); k = height/m.height
    m = m.resize((round(m.width*k), height), Image.Resampling.BICUBIC).filter(ImageFilter.GaussianBlur(1.2))
    return Image.fromarray((np.clip((np.asarray(m)/255.-.42)/.16, 0, 1)*255).astype(np.uint8))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    FIRE, SUN, ICE = (255, 50, 60), (255, 200, 30), (90, 210, 255)
    BLUES, REDS = ((18, 36, 110), (34, 84, 196), (70, 150, 240), (190, 228, 255)), ((84, 10, 26), (176, 28, 44), (232, 74, 70), (255, 178, 150))
    bosses = {}

    def add(slug, made, look, light, dark, eye=FIRE, trail=None, name=None):
        im, eyes = made
        box = im.getchannel('A').getbbox(); im = im.crop(box)
        eyes = [[(round(x-box[0], 2), round(y-box[1], 2)) for x, y in e] for e in eyes]
        im.save(OUT/f'{slug}.png', optimize=True)
        bosses[slug] = dict(name=name or slug, look=look, eyes=eyes, light=light, dark=dark, eye=eye, trail=trail)

    add('united_flero', corn(76), 'F', (255, 222, 110), (30, 60, 150), name='Pannocchia')
    add('caste_united', football(21, (238, 234, 238), (168, 160, 178), (24, 20, 30), (60, 54, 70), amount=.9), 'F',
        (245, 80, 80), (205, 30, 45), trail=[(205, 30, 45), (238, 234, 238)], name='Pallone bianco e rosso')
    add('lions_25', lion(1., BLUES), 'R', (120, 196, 255), (26, 74, 214), name='Leone blu')
    add('as_ardens', football(21, (255, 212, 40), (205, 150, 20), (215, 28, 30), (130, 12, 14)), 'F',
        (255, 214, 60), (215, 28, 30), trail=[(215, 28, 30), (255, 212, 40)], name='Pallone giallorosso')
    add('fc_mustangs', mustang(1.), 'R', (242, 239, 234), (150, 110, 20), eye=SUN, name='Mustang')
    add('gso_verolan', football(21, (150, 210, 255), (84, 150, 232), (26, 74, 214), (10, 22, 96)), 'F',
        (120, 196, 255), (26, 74, 214), trail=[(26, 74, 214), (120, 196, 255)], name='Pallone azzurro')
    add('castel_mella', castle(), 'F', (200, 226, 255), (0, 72, 120), eye=(255, 140, 40), name='Castello')
    add('castel_mella_neve', castle(True), 'F', (200, 226, 255), (0, 72, 120), eye=(255, 140, 40), name='Castello')
    add('gso_poncarale', rooster(.92), 'R', (255, 216, 50), (206, 30, 40), name='Gallo')
    add('sporting_leno', rampant(100), 'R', (255, 214, 70), (24, 66, 120), name='Leone rampante')
    add('pirati', pirate(.9), 'F', (236, 196, 200), (126, 24, 46), name='Pirata')
    add('umc', lion(1., REDS, crown=True), 'R', (255, 206, 110), (170, 26, 44), eye=ICE, name='Leone con la corona')
    add('galba_fc', laurel_ball(21), 'F', (150, 196, 255), (28, 72, 196), trail=[(28, 72, 196), (240, 244, 252)], name='Pallone con l\'alloro')
    # our flamingo, cut out of the crest: the mask, the middle of the head (the eye) and the top of the crown (the hat)
    m = flamingo_mask(); m.save(OUT/'flamingo.png', optimize=True)
    solid = np.asarray(m) > 110; dist = ndimage.distance_transform_edt(solid); dist[int(m.width*.14):] = 0
    hy, hx = np.unravel_index(np.argmax(dist), dist.shape)
    top = int(np.nonzero(solid[:, max(0, hx-20):hx+20].any(1))[0].min())
    data = {'bosses': bosses, 'flamingo': dict(size=m.size, eye=[int(hx), int(hy)], top=top)}
    (OUT/'bosses.json').write_text(json.dumps(data, separators=(',', ':')))
    if len(sys.argv) > 1:
        x = y = row = 0; sheet = Image.new('RGBA', (4*100*5, 4*105*5//2+300), (44, 28, 66, 255)); z = 5
        for slug, b in bosses.items():
            im = Image.open(OUT/f'{slug}.png'); d = ImageDraw.Draw(im)
            im = im.resize((im.width*z, im.height*z), Image.Resampling.NEAREST); d = ImageDraw.Draw(im)
            for e in b['eyes']: d.polygon([(px*z, py*z) for px, py in e], fill=(255, 60, 60, 255))
            if x+im.width > sheet.width: x, y, row = 0, y+row+10, 0
            sheet.alpha_composite(im, (x, y)) if y+im.height <= sheet.height else None
            x += im.width+10; row = max(row, im.height)
        sheet.convert('RGB').save(sys.argv[1])
    print({s: Image.open(OUT/f'{s}.png').size for s in bosses})


if __name__ == '__main__':
    main()
