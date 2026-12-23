"""4.0: the "Locandina della sfida", our fighting-game poster, made by the app for every match.

One cell of the drawing is 8 px on a 1080 px poster (k = pixels per cell: 8 full size, 4 for the preview). The home team
is always on the left. The opponent is a character taken from its crest (assets/boss, drawn by tools/make_bosses.py); a
team without one gets its own crest in big pixels. Our flamingo changes look at every round. Texts are only facts: teams,
date, time, place, round.
"""
from __future__ import annotations

import datetime as dt
import functools
import io
import json
import math
import random
import re
import unicodedata
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from pixel_fonts import pixel_text_runs

FOLDER = Path(__file__).resolve().parent/'assets'/'boss'
FORMATS = {'Storia 9:16': (1080, 1920), 'Post 4:5': (1080, 1350)}
FLAMINGOS = {'neon': 'Neon intero', 'neon_grande': 'Neon gigante', 'bianco': 'Bianco', 'rosa': 'Rosa pixel',
             'nero': 'Nero', 'testa': 'Primo piano'}
DAYS = ('LUNEDI', 'MARTEDI', 'MERCOLEDI', 'GIOVEDI', 'VENERDI', 'SABATO', 'DOMENICA')
MONTHS = ('GENNAIO', 'FEBBRAIO', 'MARZO', 'APRILE', 'MAGGIO', 'GIUGNO', 'LUGLIO', 'AGOSTO', 'SETTEMBRE', 'OTTOBRE',
          'NOVEMBRE', 'DICEMBRE')
PINK, HOT, DPINK = (255, 92, 176), (255, 40, 140), (150, 20, 90)
INK, WHITE, LGOLD, GREY = (14, 8, 24), (250, 246, 255), (255, 222, 110), (150, 140, 190)
CORE, SNOW = (255, 210, 235), (252, 252, 255)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]])/16
FLOATING = {'lions_25', 'umc', 'pirati'}          # heads: they hang in the air, over their shadow
GW = 135


# --- facts ---------------------------------------------------------------------------------------------
@functools.lru_cache(1)
def catalog():
    return json.loads((FOLDER/'bosses.json').read_text())


def boss_names():
    """{slug: name} of the characters, one line each."""
    return {slug: b['name'] for slug, b in catalog()['bosses'].items() if not slug.endswith('_neve')}


def plain(text):
    """Upper case without accents: the poster's rule (GIOVEDI, not GIOVEDÌ)."""
    text = unicodedata.normalize('NFKD', str(text or '')).encode('ascii', 'ignore').decode()
    return re.sub(r'\s+', ' ', text).strip().upper()


def _day(date):
    try:
        return dt.datetime.strptime(str(date), '%d/%m/%Y').date()
    except ValueError:
        return None


def date_line(date, kickoff):
    day = _day(date)
    text = f'{DAYS[day.weekday()]} {day.day} {MONTHS[day.month-1]}' if day else plain(date)
    return f'{text} / ORE {kickoff}' if re.fullmatch(r'\d{1,2}[:.]\d{2}', str(kickoff or '')) else text


def place_line(venue):
    """'ORATORIO PONCARALE VIA ROMA - PONCARALE BS' -> 'ORATORIO PONCARALE / VIA ROMA'."""
    text = re.sub(r'\s*[-,]\s*[A-Z\' ]+ (?:BS|\(BS\))$', '', plain(venue))
    return re.sub(r'\s*[-,/]?\s+(?=(?:VIA|VIALE|PIAZZA|PIAZZALE|LARGO|CORSO|VICOLO|STRADA|LOCALITA)\s)', ' / ', text, count=1)


def league_line(group, round_no):
    """'GIRONE D / SERIE C' -> 'CSI SERIE C / GIRONE D / GIORNATA 14'."""
    parts = [p.strip() for p in plain(group).split('/') if p.strip()]
    parts.sort(key=lambda p: not p.startswith('SERIE'))
    return ' / '.join([f'CSI {parts[0]}', *parts[1:]] + ([f'GIORNATA {round_no}'] if round_no else [])) if parts else ''


def boss_for(opponent):
    """The character of this opponent, or 'stemma' (its crest in pixels)."""
    import crests
    slug = crests.match(opponent)
    return slug if slug in catalog()['bosses'] else 'stemma'


def flamingo_for(round_no):
    """A different flamingo at each round, never the same twice in a row."""
    order = ('neon', 'bianco', 'neon_grande', 'rosa', 'testa', 'nero')
    return order[int(round_no or 0) % len(order)]


def is_christmas(date):
    day = _day(date)
    return bool(day and ((day.month == 12 and day.day >= 8) or (day.month == 1 and day.day <= 6)))


def from_match(match, group='GIRONE D / SERIE C'):
    """The poster's data from the week's match."""
    opponent, ours = plain(match.get('opponent')), plain(match.get('our_name') or 'FLAMINGOS')
    away = match.get('our_side') == 'Ospiti'
    number = int(match.get('round') or 0)
    return dict(home=opponent if away else ours, away=ours if away else opponent, our_side='away' if away else 'home',
                opponent=opponent, date=date_line(match.get('date'), match.get('kickoff')), place=place_line(match.get('venue')),
                league=league_line(group, number), round=f'GIORNATA {number}' if number else 'AMICHEVOLE',
                boss=boss_for(opponent), flamingo=flamingo_for(number), christmas=is_christmas(match.get('date')),
                poll=False, format='Storia 9:16')


# --- drawing tools ---------------------------------------------------------------------------------------
def _spread(a):
    g = a.copy(); g[1:] |= a[:-1]; g[:-1] |= a[1:]; g[:, 1:] |= a[:, :-1]; g[:, :-1] |= a[:, 1:]
    return g


def _solid(size, color, mask):
    out = Image.new('RGBA', size, (*color, 255)); out.putalpha(mask)
    return out


class Scene:
    """The poster being painted, k pixels per cell. Positions in poster px (1080 wide)."""

    def __init__(self, w, h, k):
        self.k, self.f, self.W, self.H = k, k/8, round(w*k/8), round(h*k/8)
        self.gh = math.ceil(h/8)
        self.low = Image.new('RGBA', (GW, self.gh), (*INK, 255)); self.img = None

    def up(self):
        self.img = self.low.resize((GW*self.k, self.gh*self.k), Image.Resampling.NEAREST).crop((0, 0, self.W, self.H))

    def n(self, v): return round(v*self.f)
    def box(self, *b): return tuple(round(v*self.f) for v in b)

    def glow(self, mask, color, radius, times=1, strength=1.):
        """Coloured light around a full-size mask, blurred at a quarter of the size."""
        small = mask.resize((max(1, self.W//4), max(1, self.H//4)), Image.Resampling.BOX).filter(ImageFilter.GaussianBlur(radius*self.f/4))
        small = small.point([round(255*(1-(1-min(1, v/255*strength))**times)) for v in range(256)])
        self.img.alpha_composite(_solid(self.img.size, color, small.resize(self.img.size, Image.Resampling.BILINEAR)))

    def light(self, box, color, alpha, radius):
        m = Image.new('L', (self.W, self.H)); ImageDraw.Draw(m).ellipse(self.box(*box), fill=alpha)
        self.glow(m, color, radius)

    def cells(self, sprite, x, y, scale=1.):
        """A sprite at cell (x, y) as a full-size layer."""
        size = (max(1, round(sprite.width*self.k*scale)), max(1, round(sprite.height*self.k*scale)))
        layer = Image.new('RGBA', (self.W, self.H))
        layer.paste(sprite.resize(size, Image.Resampling.NEAREST), (round(x*self.k), round(y*self.k)))
        return layer

    def text(self, words, color, size, width=1060, style='CRT Scoreboard'):
        return pixel_text_runs([(words, color)], style, size, width, self.f)

    def put(self, im, x, y, anchor='c', shadow=None, off=6, glow=0, glow_color=None):
        if im is None:
            return (x, y, x, y)
        x, y = self.n(x), self.n(y)
        px = x-im.width//2 if anchor == 'c' else x if anchor == 'l' else x-im.width
        py = y-im.height//2
        if glow:
            m = Image.new('L', (self.W, self.H)); m.paste(im.getchannel('A'), (px, py)); self.glow(m, glow_color, glow)
        if shadow:
            self.img.paste(shadow, (px+self.n(off), py+self.n(off)), im.getchannel('A'))
        self.img.paste(im, (px, py), im)
        return tuple(v/self.f for v in (px, py, px+im.width, py+im.height))

    def rect(self, box, fill=None, line=None, width=0):
        x0, y0, x1, y1 = self.box(*box)
        ImageDraw.Draw(self.img).rectangle((x0, y0, max(x0, x1), max(y0, y1)), fill=fill, outline=line, width=max(1, self.n(width)) if line else 0)


def _dither(low, y0, y1, top, bottom):
    a = np.array(low); yy, xx = np.mgrid[y0:y1, 0:low.width]
    mix = BAYER[yy % 4, xx % 4] < (yy-y0)/max(1, y1-y0-1)
    a[y0:y1, :, :3] = np.where(mix[..., None], bottom, top)
    return Image.fromarray(a)


def _stars(d, n, area, seed, colors):
    rnd = random.Random(seed)
    for _ in range(n):
        d.point((rnd.randrange(area[0], area[2]), rnd.randrange(area[1], area[3])), fill=(*rnd.choice(colors), 255))


def _dark(c, k):
    return tuple(int(v*k) for v in c)


def _ground(low, floor, line, base, left, snow):
    """The perspective pitch: pink at home, in their colours away, white under the snow."""
    d = ImageDraw.Draw(low); gh = low.height
    d.rectangle((0, floor, GW, gh), fill=(*((226, 232, 246) if snow else base), 255))
    if snow:
        a = np.array(low); yy, xx = np.mgrid[floor:gh, 0:GW]
        a[floor:gh][BAYER[yy % 4, xx % 4] < np.clip((yy-floor)/60, 0, .5)] = (196, 206, 230, 255)
        low = Image.fromarray(a); d = ImageDraw.Draw(low)
    y, step, far = floor, 1, 60 if left else GW-60
    while y < gh:
        d.line((0, y, GW, y), fill=(*line, 255)); step += 1; y += step
    for x in range(-300, GW+300, 14):
        d.line((far+(x-far)*.12, floor, x, gh), fill=(*line, 255))
    return low


# --- the flamingo ------------------------------------------------------------------------------------------
@functools.lru_cache(4)
def _mask(mirror):
    m = Image.open(FOLDER/'flamingo.png').convert('L')
    return m.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if mirror else m


@functools.lru_cache(24)
def flamingo(cols, mirror, body=None, line=WHITE, body2=None):
    """Our flamingo in cells, `cols` wide; mirror=True looks right. body=None: only the outline."""
    m = _mask(mirror); k = m.width/cols
    small = np.pad(np.asarray(m.resize((cols, round(m.height/k)), Image.Resampling.BOX)) > 110, 1)
    a = np.zeros((*small.shape, 4), np.uint8)
    a[_spread(small) & ~small] = (*line, 255)
    if body is not None:
        yy, xx = np.mgrid[0:small.shape[0], 0:small.shape[1]]
        a[small] = (*body, 255)
        if body2 is not None:
            a[small & (BAYER[yy % 4, xx % 4] < .5)] = (*body2, 255)
    return Image.fromarray(a), small


def _eye_of(cols, mirror):
    f = catalog()['flamingo']; k = f['size'][0]/cols; x, y = f['eye']
    return ((f['size'][0]-x if mirror else x)/k+1, y/k+1, f['top']/k+1)


def _hat(w):
    """The Santa hat in cells and the middle of its brim."""
    h = int(w*.95); im = Image.new('RGBA', (w+14, h+6)); d = ImageDraw.Draw(im); q = lambda pts: [(x+1, y+1) for x, y in pts]
    d.polygon(q([(2, h), (w*.18, h*.45), (w*.45, h*.12), (w*.78, h*.04), (w+5, h*.22), (w+7, h*.5), (w+4, h*.45), (w*.9, h*.3), (w-1, h)]), fill=(226, 36, 44, 255))
    d.polygon(q([(w*.78, h*.04), (w+5, h*.22), (w+7, h*.5), (w+4, h*.45), (w*.9, h*.3)]), fill=(160, 16, 30, 255))
    d.rectangle((1, h-1, w+2, h+2), fill=(*SNOW, 255)); d.ellipse((w+4, h*.48+1, w+10, h*.48+7), fill=(*SNOW, 255))
    a = np.array(im); al = a[..., 3] > 0; a[_spread(al) & ~al] = (*INK, 255)
    return Image.fromarray(a), (w/2+1, h+1)


def _face(grid, x, y, r):
    """Mark the cells around a face: the VS never goes there."""
    grid[max(0, int(y-r)):int(y+r)+1, max(0, int(x-r)):int(x+r)+1] = 6


def _draw_flamingo(s, kind, left, floor, band, hat, rival):
    """Paint our flamingo on its side. `rival`: the cells (x0, x1) taken by the opponent.
    Returns its footprint in cells (a grid: 1 the body, 6 around the head)."""
    mirror = left                                              # on the left it looks right, towards the opponent
    cols, dy, dx = {'neon': (66, -68, 1), 'neon_grande': (108, -84, -42), 'bianco': (62, -65, 4), 'rosa': (64, -67, 2),
                    'nero': (66, -68, 1), 'testa': (168, -84, -84)}[kind]
    look = {'neon': (None, WHITE, None), 'neon_grande': (None, WHITE, None), 'bianco': (WHITE, INK, None),
            'rosa': (HOT, WHITE, PINK), 'nero': ((26, 12, 34), HOT, None), 'testa': (HOT, CORE, PINK)}[kind]
    art, solid = flamingo(cols, mirror, look[0], look[1], look[2])
    x = dx if left else GW-art.width-dx
    if kind in ('neon_grande', 'testa'):                       # the big ones: the head always clear of the opponent
        show = 56 if kind == 'neon_grande' else 46
        x = max(show, min(x+art.width, rival[0]+7))-art.width if left else min(GW-show, max(x, rival[1]-7))
    y = floor+dy+(9 if hat else 0)                              # room for the hat under the round
    if kind in ('neon', 'bianco', 'rosa', 'nero'):             # standing on the pitch
        y = floor+22-art.height
        y = max(y, floor-84)
    layer = s.cells(art, x, y)
    ImageDraw.Draw(layer).rectangle((0, s.n(band), s.W, s.H), fill=(0, 0, 0, 0))
    mask = layer.getchannel('A')
    if kind.startswith('neon'):
        size = 7 if s.k >= 8 else 3
        tube = mask.filter(ImageFilter.MaxFilter(size))
        ImageDraw.Draw(tube).rectangle((0, s.n(band), s.W, s.H), fill=0)
        s.glow(tube, HOT, 40, 2); s.glow(tube, HOT, 14, 3)
        s.img.alpha_composite(_solid(s.img.size, HOT, tube))
        s.img.alpha_composite(_solid(s.img.size, CORE, tube.filter(ImageFilter.MinFilter(5 if s.k >= 8 else 3))))
    else:
        s.glow(mask, HOT, 30, 2)
        if kind == 'bianco':                                   # a hard pink shadow, like a sticker
            shadow = ImageChops.offset(mask, s.n(-14 if left else 14), s.n(14))
            s.img.alpha_composite(_solid(s.img.size, HOT, shadow))
        s.img.alpha_composite(layer)
    # the lit eye, tilted towards the opponent
    ex, ey, top = _eye_of(cols, mirror); X, Y = (x+ex)*8, (y+ey)*8; q = 1 if left else -1
    z = cols/104 if cols > 80 else .85
    eye = Image.new('L', (s.W, s.H))
    ImageDraw.Draw(eye).polygon([s.box(X+q*a*z, Y+b*z) for a, b in ((-20, -8), (20, 2), (18, 14), (-18, 4))], fill=255)
    fire = (255, 50, 60) if kind not in ('rosa', 'testa') else LGOLD
    s.glow(eye, fire, 22*z, 4); s.glow(eye, (255, 120, 40), 8*z, 2)
    s.img.alpha_composite(_solid(s.img.size, WHITE if kind != 'bianco' else (255, 60, 80), eye))
    if hat:
        cap, (cx, cy) = _hat(max(10, round(cols*.125)))
        tilt = 14 if left else -14
        if left:
            cap = cap.transpose(Image.Transpose.FLIP_LEFT_RIGHT); cx = cap.width-cx
        w0, h0 = cap.size; cap = cap.rotate(tilt, expand=True, resample=Image.Resampling.NEAREST)
        a = math.radians(tilt); vx, vy = cx-w0/2, cy-h0/2
        bx, by = cap.width/2+vx*math.cos(a)+vy*math.sin(a), cap.height/2-vx*math.sin(a)+vy*math.cos(a)
        s.img.alpha_composite(s.cells(cap, x+ex-bx, y+top-by))
    grid = np.zeros((s.gh, GW), np.int32); h, w = solid.shape
    x0, y0 = max(0, x), max(0, y)
    part = solid[y0-y:min(h, s.gh-y), x0-x:min(w, GW-x)]
    grid[y0:y0+part.shape[0], x0:x0+part.shape[1]] = part
    _face(grid, x+ex, y+ey, 9)
    return grid


# --- the opponent -------------------------------------------------------------------------------------------
def _crest_boss(data):
    """No character for this team: its own crest, in cells."""
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > 40 else 0).getbbox(); im = im.crop(box) if box else im
    f = 72/max(im.size); im = im.resize((max(8, round(im.width*f)), max(8, round(im.height*f))), Image.Resampling.BOX)
    alpha = im.getchannel('A').point(lambda v: 255 if v > 120 else 0)
    im = im.convert('RGB').quantize(24, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE).convert('RGBA'); im.putalpha(alpha)
    a = np.pad(np.array(im), ((1, 1), (1, 1), (0, 0))); al = a[..., 3] > 0; a[~al] = 0; a[_spread(al) & ~al] = (*INK, 255)
    return Image.fromarray(a)


def boss(config, crest=None):
    """(sprite, facts) of the opponent's character."""
    slug = config.get('boss') or 'stemma'
    known = catalog()['bosses']
    if slug == 'castel_mella' and config.get('christmas'):
        slug = 'castel_mella_neve'
    if slug in known:
        return Image.open(FOLDER/f'{slug}.png').convert('RGBA'), dict(known[slug], slug=slug)
    import team_colors
    pair = team_colors.pair(team_colors.parse(team_colors.girone_words(config.get('opponent', '')))) or ((120, 120, 160), (60, 60, 90), WHITE)
    facts = dict(slug='stemma', look='F', eyes=[], light=pair[2], dark=pair[0], eye=(255, 50, 60), trail=None)
    if crest:
        try:
            return _crest_boss(crest), facts
        except Exception:                                      # a broken picture: the plain ball
            pass
    ball = known['galba_fc']
    return Image.open(FOLDER/'galba_fc.png').convert('RGBA'), dict(facts, eyes=ball['eyes'])


def _draw_boss(s, sprite, b, left, floor, band, ceiling):
    """The opponent on its side, looking at the flamingo. Returns its footprint in cells."""
    eyes = b['eyes']; light, dark = tuple(b['light']), tuple(b['dark'])
    flip = (b['look'] == 'R' and not left) or (b['look'] == 'L' and left)
    if flip:
        sprite = sprite.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        eyes = [[(sprite.width-x, y) for x, y in e] for e in eyes]
    floats = b['slug'] in FLOATING
    feet = floor+(24 if b['slug'].startswith('castel') else 25)
    room = (feet-4 if floats else feet)-ceiling
    scale = min(1., room/sprite.height, 80/sprite.width)
    if sprite.height < 50: scale = min(1.12, room/sprite.height)                    # the balls a bit bigger
    w, h = sprite.width*scale, sprite.height*scale
    margin = -4 if w > 76 else 0 if w > 68 else 6 if w > 56 else 14
    x = margin if left else GW-w-margin
    y = feet-h if not floats else min(feet-8-h, (ceiling+feet)/2-h/2+2)
    return dict(sprite=sprite, eyes=eyes, x=x, y=y, w=w, h=h, scale=scale, feet=feet, floats=floats, light=light, dark=dark,
                trail=b.get('trail'), eye=tuple(b['eye']), left=left, windows=b['slug'].startswith('castel'))


def _paint_boss(s, p):
    layer = s.cells(p['sprite'], p['x'], p['y'], p['scale'])
    s.glow(layer.getchannel('A'), p['dark'], 18, 2)
    s.img.alpha_composite(layer)
    if p['eyes']:
        eye = Image.new('L', (s.W, s.H)); d = ImageDraw.Draw(eye)
        for e in p['eyes']:
            d.polygon([(round((p['x']+x*p['scale'])*s.k), round((p['y']+y*p['scale'])*s.k)) for x, y in e], fill=255)
        s.glow(eye, p['eye'], 16, 3); s.glow(eye, tuple(min(255, v+60) for v in p['eye']), 6, 2)
        if p['windows']:                                        # the castle's windows keep their own drawing
            s.img.alpha_composite(layer)
        else:
            s.img.alpha_composite(_solid(s.img.size, (255, 240, 205), eye))
    grid = np.zeros((s.gh, GW), np.int32)
    a = np.asarray(layer.getchannel('A').resize((GW, math.ceil(s.H/s.k)), Image.Resampling.BOX)) > 60
    grid[:a.shape[0], :a.shape[1]] = a[:s.gh]
    for e in p['eyes']:
        _face(grid, p['x']+sum(q[0] for q in e)/len(e)*p['scale'], p['y']+sum(q[1] for q in e)/len(e)*p['scale'], 9)
    return grid


# --- the poster -----------------------------------------------------------------------------------------------
def _bar(s, x0, x1, light, dark, y):
    s.rect((x0-4, y-4, x1+4, y+50), INK); s.rect((x0, y, x1, y+46), (40, 10, 30), (230, 225, 240), 4)
    s.rect((x0+8, y+8, x1-8, y+38), dark); s.rect((x0+8, y+8, x1-8, y+21), light); s.rect((x0+8, y+8, x1-8, y+11), WHITE)
    for x in range(x0+48, x1-8, 40): s.rect((x, y+8, x+2, y+38), (40, 10, 30))


def _versus(s, size):
    """VS with a warm-to-pink gradient and a dark edge."""
    a = np.array(s.text('VS', WHITE, size)); hgt = a.shape[0]; t = np.linspace(0, 1, hgt)[:, None]
    stops = np.array([(255, 250, 230), (255, 170, 210), HOT], np.float32)
    col = np.where(t < .5, stops[0]+(stops[1]-stops[0])*t*2, stops[1]+(stops[2]-stops[1])*(t*2-1))
    a[..., :3] = col[:, None].astype(np.uint8)
    pad = max(2, s.n(9)); im = Image.new('RGBA', (a.shape[1]+2*pad, hgt+2*pad)); im.paste(Image.fromarray(a), (pad, pad))
    edge = im.getchannel('A').filter(ImageFilter.MaxFilter(2*(pad-1)+1))
    out = _solid(im.size, INK, edge); out.alpha_composite(im)
    return out


def _free_spot(busy, w, h, area, near):
    """The spot for a w x h (cells) label in `area` that covers least of `busy`, close to `near`."""
    total = np.pad(busy.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    best = None
    for y in range(area[1], max(area[1]+1, area[3]-h), 2):
        for x in range(area[0], max(area[0]+1, area[2]-w), 2):
            x1, y1 = min(busy.shape[1], x+w), min(busy.shape[0], y+h)
            hit = int(total[y1, x1]-total[y, x1]-total[y1, x]+total[y, x])
            cost = hit*.32+math.hypot((x+w/2-near[0])*1.3, y+h/2-near[1])
            if best is None or cost < best[0]:
                best = (cost, x+w/2, y+h/2)
    return best[1], best[2]


def _tube(img, k, lines=.82, vignette=.4):
    """The old TV: scan lines, darker corners, a hint of colour split."""
    a = np.asarray(img.convert('RGB')); h, w = a.shape[:2]
    row = np.ones(h, np.float32); step = max(2, k//2); row[::step] = lines
    if step > 2: row[1::step] = (1+lines)/2
    yy = ((np.arange(h, dtype=np.float32)-h/2)/(h/2))**2; xx = ((np.arange(w, dtype=np.float32)-w/2)/(w/2))**2
    shift = max(1, k//4); out = np.empty_like(a)
    for c, move in ((0, shift), (1, 0), (2, -shift)):
        gain = (1-vignette*(xx[None]+yy[:, None])/2)*row[:, None]
        out[..., c] = np.clip(np.roll(a[..., c], move, axis=1)*gain, 0, 255)
    return Image.fromarray(out)


def render(config, crest=None, k=8, only=None):
    """The poster (RGB). crest: bytes of the opponent's crest, used only without a character of its own.
    only='flamingo' or 'boss': one figure without texts (the pictures of the gallery)."""
    w, h = FORMATS.get(config.get('format'), FORMATS['Storia 9:16'])
    story = h > 1400
    s = Scene(w, h, k)
    dy, hud, band = (36, 250, 1450) if story else (0, 0, 1150)
    floor = 118+dy
    ours_left = config.get('our_side') != 'away'
    snow = bool(config.get('christmas'))
    sprite, facts = boss(config, crest)
    light, dark = tuple(facts['light']), tuple(facts['dark'])
    poll = bool(config.get('poll')) and story
    ceiling = 98 if poll else (66 if story else 34)
    # sky and pitch
    top_sky, low_sky = ((8, 8, 30), (26, 34, 84)) if snow else ((10, 6, 30), (60, 12, 50) if ours_left else tuple(int(8+v*.2) for v in dark))
    s.low = _dither(s.low, 0, floor, top_sky, low_sky)
    d = ImageDraw.Draw(s.low); tones = (WHITE, tuple((v+255)//2 for v in light)); seed = sum(map(ord, config.get('opponent', '')))
    _stars(d, 40, (0, 32+dy, GW, floor-34), seed, tones)
    if story: _stars(d, 22, (0, 2, GW, 28), seed+2, tones)
    line = (110, 20, 80) if ours_left else tuple(int(v*.5) for v in dark)
    if snow: line = (60, 130, 196) if not ours_left else (236, 120, 180)
    s.low = _ground(s.low, floor, line, (22, 6, 30) if ours_left else tuple(int(8+v*.1) for v in dark), ours_left, snow)
    d = ImageDraw.Draw(s.low); d.line((0, floor-1, GW, floor-1), fill=(*(HOT if ours_left else light), 255))
    p = _draw_boss(s, sprite, facts, not ours_left, floor, band, ceiling)
    cx = p['x']+p['w']/2
    if p['trail'] and only != 'flamingo':                                             # a ball rolls in with its striped trail
        r, cy = p['h']/2, p['y']+p['h']/2
        for y in range(int(cy-r+2), int(cy+r-1)):
            color = tuple(p['trail'][int((y-(cy-r))//4) % 2])
            for x in (range(int(cx), GW) if not p['left'] else range(int(cx), -1, -1)):
                t = abs(x-cx)/max(1, (GW-cx) if not p['left'] else cx)
                if t < .45 or BAYER[y % 4, x % 4] < 1-(t-.45)/.55:
                    d.point((x+int(-(y-cy)*.35), y), fill=(*color, 255))
    shade = (150, 166, 206) if snow else (6, 2, 14)
    if only != 'flamingo': d.ellipse((cx-p['w']*.42, p['feet']-4, cx+p['w']*.42, p['feet']+3), fill=(*shade, 255))
    s.up()
    # coloured light on both sides
    left_box, right_box = (-260, 600+dy*8, 600, 1220+dy*8), (480, 600+dy*8, 1340, 1220+dy*8)
    s.light(right_box if ours_left else left_box, dark if sum(dark) > 150 else light, 110, 90)
    s.light(left_box if ours_left else right_box, HOT, 110, 80)
    kind = config.get('flamingo') if config.get('flamingo') in FLAMINGOS else 'neon'
    rival = (int(p['x']), int(p['x']+p['w']))
    if only:
        _paint_boss(s, p) if only == 'boss' else _draw_flamingo(s, kind, ours_left, floor, band, False, rival)
        return _tube(s.img, k)
    if kind in ('neon_grande', 'testa'):                       # the big ones stay behind the opponent
        mine = _draw_flamingo(s, kind, ours_left, floor, band, snow, rival); theirs = _paint_boss(s, p)
    else:
        theirs = _paint_boss(s, p); mine = _draw_flamingo(s, kind, ours_left, floor, band, snow, rival)
    if snow:
        rnd, flakes = random.Random(19), Image.new('RGBA', (GW, s.gh)); fd = ImageDraw.Draw(flakes)
        for _ in range(260 if story else 180):
            x, y = rnd.randrange(GW), rnd.randrange(s.gh)
            if rnd.random() < .18: fd.point([(x, y), (x-1, y), (x+1, y), (x, y-1), (x, y+1)], fill=(*SNOW, 235))
            else: fd.point((x, y), fill=(*SNOW, rnd.choice((150, 200, 240))))
        s.img.alpha_composite(s.cells(flakes, 0, 0))
    # dark bands: behind the bars at the top, under the information strip
    veil = Image.new('L', (1, h))
    for y in range(h):
        if story:
            v = (0 if y < 110 else 235*(y-110)/(hud-120) if y < hud-10 else 235 if y < hud+250 else 235*(1-(y-hud-250)/80) if y < hud+330 else 0)
            if y > band+215: v = 120+135*(y-band-215)/(h-band-215)
        else:
            v = 245 if y < 250 else 245*(1-(y-250)/70) if y < 320 else 0
        veil.putpixel((0, y), int(max(0, min(255, v))))
    s.img.alpha_composite(_solid(s.img.size, INK, veil.resize(s.img.size, Image.Resampling.BILINEAR)))
    strip = 215 if story else 200
    s.rect((0, band, 1080, band+strip), INK)
    # bars, names, round
    mine_c, their_c = (PINK, DPINK, HOT), (light, dark, dark)
    for x0, x1, colors, tag, name, anchor in ((30, 470, mine_c if ours_left else their_c, 'P1', config['home'], 'l'),
                                              (610, 1050, their_c if ours_left else mine_c, 'P2', config['away'], 'r')):
        _bar(s, x0, x1, colors[0], colors[1], 66+hud)
        chip = colors[2] if sum(colors[2]) > 120 else colors[0]
        label = s.text(tag, INK if sum(chip) > 380 else WHITE, 18); bw = label.width/s.f+20
        bx = x0 if anchor == 'l' else x1-bw
        s.rect((bx, 22+hud, bx+bw, 50+hud), chip); s.put(label, bx+10, 36+hud, 'l')
        s.put(s.text(name, colors[0], 34, 460), x0 if anchor == 'l' else x1, 156+hud, anchor, INK, 4)
    s.rect((482, 50+hud, 598, 128+hud), INK, LGOLD, 4); s.put(s.text('99', WHITE, 52), 540, 90+hud)
    box = s.put(s.text(config.get('round') or 'VS', WHITE, 40, 700, 'CRT Terminal'), 540, 222+hud)
    for x0, x1 in ((80, box[0]-30), (box[2]+30, 1000)): s.rect((x0, 220+hud, x1, 223+hud), (90, 70, 120))
    # VS where neither of them stands
    busy = np.maximum(mine, theirs)
    vs = _versus(s, 128); vw, vh = math.ceil(vs.width/k)+1, math.ceil(vs.height/k)+1
    zone = (14, 98 if poll else 74 if story else 38, GW-14, floor+20)
    vx, vy = _free_spot(busy, vw, vh, zone, (GW/2, floor-26))
    s.put(vs, vx*8, vy*8, glow=24, glow_color=HOT)
    # the information strip
    s.rect((0, band, 1080, band+6), HOT)
    if story: s.rect((0, band+209, 1080, band+215), HOT)
    if snow: _lights(s, band)
    s.put(s.text(config.get('date', ''), WHITE, 40, 1020), 540, band+(62 if snow else 58))
    s.put(s.text(config.get('place', ''), PINK, 24, 1020), 540, band+(118 if snow else 116))
    s.put(s.text(config.get('league', ''), GREY, 22, 1020, 'CRT Terminal'), 540, band+164)
    return _tube(s.img, k)


def _lights(s, band):
    """Christmas lights along the strip."""
    wave = lambda x: band-4+14*math.sin(math.pi*((x % 180)/180))
    d = ImageDraw.Draw(s.img); d.line([s.box(x, wave(x)) for x in range(0, 1081, 6)], fill=(30, 60, 36, 255), width=max(1, s.n(4)))
    colors = ((226, 36, 44), (40, 200, 90), LGOLD, (80, 160, 255), PINK)
    for i, x in enumerate(range(30, 1080, 60)):
        y = wave(x)+4; c = colors[i % 5]
        m = Image.new('L', (s.W, s.H)); ImageDraw.Draw(m).ellipse(s.box(x-14, y-4, x+14, y+26), fill=150); s.glow(m, c, 10)
        d.rectangle(s.box(x-3, y-2, x+3, y+2), fill=(40, 40, 50, 255)); d.ellipse(s.box(x-7, y+2, x+7, y+20), fill=(*c, 255))


def export(config, crest=None, kind='png', hd=True):
    """The finished file: PNG or JPG, doubled (2160 px wide) so WhatsApp and Instagram do not soften it."""
    im = render(config, crest, 8)
    if hd:
        im = im.resize((im.width*2, im.height*2), Image.Resampling.NEAREST)
    out = io.BytesIO()
    im.save(out, 'JPEG', quality=93, subsampling=0) if kind == 'jpg' else im.save(out, 'PNG')
    return out.getvalue()
