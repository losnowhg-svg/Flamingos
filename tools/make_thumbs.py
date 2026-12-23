"""4.0: the pictures of the style gallery (static/stile/*.webp), one per preset, layout and style option.

    python tools/make_thumbs.py            # all of them, about two minutes
    python tools/make_thumbs.py preset     # one group only

Run it again after adding a preset or an option (tests/test_v400.py says which picture is missing).
"""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PIL import Image
import atmospheres
import frames
import gallery
import layouts
import themes
import title_fx
from crt_presets import PRESET_IDS, apply_preset, output_image
from studio_state import MODULES, defaults

OUT = ROOT/'static'/'stile'
LOGO = (ROOT/'assets'/'flamingos_logo.jpg').read_bytes()
AWAY = (ROOT/'assets'/'stemmi'/'sporting_leno.png').read_bytes()
TEAMS = ('UMC', 'FC MUSTANGS', 'CASTE UNITED', 'UNITED FLERO', 'GSO PONCARALE', 'SPORTING LENO', 'FLAMINGOS',
         'AS ARDENS 2002', 'PIRATI', 'LIONS 25')


def sample(template):
    config = defaults(template)
    config.update(theme='none', decor='nessuno', atmosphere='standard', frame_style='nessuna', texture_fx='nessuna')
    if 'weather_auto' in config:
        config['weather_auto'] = False
    if template in ('Matchday Screen', 'Full Time'):
        config.update(home_name='FLAMINGOS', away_name='SPORTING LENO', date='21/01/2027')
    if template == 'Matchday Screen':
        config.update(kickoff='21:00', venue='VIA FORNACI, 82')
    if template == 'Full Time':
        config.update(home_score=4, away_score=2, home_scorers='TEU x2\nCAVA\nTABE', away_scorers='')
    if template == 'Convocati':
        config.update(opponent='SPORTING LENO', date='21/01/2027', kickoff='21:00', meeting_time='20:00', venue='VIA FORNACI, 82')
    if template == 'Classifica':
        for i, name in enumerate(TEAMS):
            config['standings'][i].update(pos=i+1, team=name, pt=30-3*i, g=12, v=9-i, n=1, p=2+i, gf=50-2*i, gs=20+2*i)
        config['team_count'] = len(TEAMS)
    return config


def draw(template, config, path, box=None):
    module = MODULES[template]
    prepared = module.scene(config, LOGO, AWAY if template in ('Matchday Screen', 'Full Time') else None, None, 1)
    prepared[0].info['format'] = 'Post 4:5'
    image = output_image(module.compose(prepared, 999, False), 'Post 4:5', 1).convert('RGB')
    if box:
        image = image.crop(tuple(round(v*s) for v, s in zip(box, image.size*2)))
    image = image.resize(gallery.SIZE)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path, 'WEBP', quality=62, method=6)


def posters():
    """The strips of the Locandina page: each flamingo and each opponent alone, on its half of the pitch."""
    import poster_renderer as pr
    base = dict(pr.from_match(dict(opponent='GALBA FC', our_side='Casa', date='', kickoff='', venue='', round=1)), format='Post 4:5')
    def save(image, box, name):
        image.crop(box).resize(gallery.SIZE, Image.Resampling.LANCZOS).save(OUT/name, 'WEBP', quality=70, method=6)
    for kind in pr.FLAMINGOS:
        save(pr.render(dict(base, flamingo=kind), None, 4, 'flamingo'), (0, 130, 356, 575), f'fenicottero-{kind}.webp')
    for slug in pr.boss_names():
        save(pr.render(dict(base, boss=slug), None, 4, 'boss'), (184, 130, 540, 575), f'boss-{slug}.webp')


def specials():
    """The Classifica looks: the screen, Camino and Condominio."""
    import classifica_special as cs
    config = sample('Classifica')
    draw('Classifica', apply_preset(config, 'pc90'), OUT/'special-schermo.webp')
    for style in cs.STYLES:
        if style != 'schermo':
            image = cs.render(dict(config, special=style), LOGO, 'Post 4:5', 'inverno')
            image.resize(gallery.SIZE, Image.Resampling.LANCZOS).save(OUT/f'special-{style}.webp', 'WEBP', quality=74, method=6)


def main(groups):
    if 'poster' in groups:
        posters()
    if 'special' in groups:
        specials()
    for template, slug in gallery.SLUG.items():
        if 'preset' in groups:
            for preset in PRESET_IDS:
                draw(template, apply_preset(sample(template), preset), OUT/f'{slug}-preset-{preset}.webp')
        if 'layout' in groups and template in layouts.LAYOUTS:
            for layout in layouts.options(template):
                draw(template, layouts.apply(template, sample(template), layout), OUT/f'{slug}-layout-{layout}.webp')
    base = apply_preset(sample('Matchday Screen'), 'arcade')
    corner, title, panel, edge = (0, 0, .34, .34), (.2, .24, .52, .56), (.14, .6, .44, .9), None
    for group, field, options, box in (
            ('atmosphere', 'atmosphere', atmospheres.ATMOSPHERES, edge), ('decor', 'decor', atmospheres.DETAILS, (.5, .5, 1, 1)),
            ('frame', 'frame_style', frames.FRAMES, edge), ('texture', 'texture_fx', frames.TEXTURES, corner),
            ('title', 'title_fx', title_fx.EFFECTS, title), ('panel', 'panel_style', gallery.PANEL_STYLES, panel),
            ('theme', 'theme', [t for t in themes.CHOICES if t != 'auto'], edge)):
        if group not in groups:
            continue
        for option in options:
            if option == 'rotazione':
                continue
            config = copy.deepcopy(base)
            config[field] = option
            draw('Matchday Screen', config, OUT/f'{group}-{option}.webp', box)


if __name__ == '__main__':
    main(set(sys.argv[1:]) or {'preset', 'layout', 'atmosphere', 'decor', 'frame', 'texture', 'title', 'panel', 'theme', 'poster', 'special'})
    files = list(OUT.glob('*.webp'))
    print(len(files), 'miniature,', round(sum(f.stat().st_size for f in files)/1e6, 2), 'MB')
