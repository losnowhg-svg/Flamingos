"""4.0: styles chosen by looking at them: a strip of pictures instead of a menu of names.

picker() draws one button per option, with its picture (static/stile/<name>.webp, made by tools/make_thumbs.py)
as the background. The pictures are plain static files: the browser keeps them, a tap does not send them again.
"""
from __future__ import annotations

from pathlib import Path

from crt_presets import PANEL_STYLES          # noqa: F401  (used by tools/make_thumbs.py)

SIZE = (176, 220)
SLUG = {'Matchday Screen': 'matchday', 'Convocati': 'convocati', 'Full Time': 'fulltime', 'Classifica': 'classifica',
        'Calendario': 'calendario'}
FOLDER = Path(__file__).resolve().parent/'static'/'stile'
URL = 'app/static/stile/'
VERSION = '400'                                        # new pictures with the same name: raise it
SHORT = {'rotazione': 'Cambia da solo', 'standard': 'Originale', 'nessuno': 'Nessuno', 'nessuna': 'Nessuna',
         'none': 'Nessuno', 'auto': 'Automatico'}


def picture(group, option, template=None):
    """File name of an option's picture, '' when there is none (rotation, automatic)."""
    name = f'{SLUG[template]}-{group}-{option}.webp' if template in SLUG else f'{group}-{option}.webp'
    return name if (FOLDER/name).exists() else ''


def short(option, label):
    """'04 / Arcade club' -> 'Arcade club'; long explanations stay out of the tile."""
    if option in SHORT:
        return SHORT[option]
    return str(label).split(' / ')[-1].split(' (')[0]


CSS = '''<style class="fs-css">
[class*="st-key-strip_"]{gap:10px!important;padding:4px 2px 10px!important}
[class*="st-key-strip_"] .stButton{width:112px!important;flex:0 0 auto}
[class*="st-key-strip_"] .stButton button{width:112px;height:172px;padding:0!important;border-radius:14px!important;border:1.5px solid #3c2d44!important;background-color:#19131f!important;background-repeat:no-repeat!important;background-position:top center!important;background-size:100% 138px!important;align-items:flex-end!important;overflow:hidden}
[class*="st-key-strip_"] .stButton button>div{width:100%;height:auto;align-self:flex-end}
[class*="st-key-strip_"] .stButton button p{font-size:11.5px!important;font-weight:650;line-height:32px!important;height:32px;margin:0!important;white-space:nowrap!important;overflow:hidden;text-overflow:ellipsis;padding:0 6px;text-align:center;background:#19131f;color:#d9cbe0}
[class*="st-key-strip_"] .stButton button:hover{border-color:#F268A8!important}
@media (max-width:640px){
 [class*="st-key-strip_"]{flex-wrap:nowrap!important;overflow-x:auto!important;overflow-y:hidden;scroll-snap-type:x proximity;-webkit-overflow-scrolling:touch;scrollbar-width:none;margin-right:-.8rem!important;padding-right:.8rem!important}
 [class*="st-key-strip_"]::-webkit-scrollbar{display:none}
 [class*="st-key-strip_"] .stButton{scroll-snap-align:start}
}
</style>'''


# Two arrows in a circle: the option that changes by itself.
SPIN = ("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 112 138'%3E%3Cg fill='none' stroke='%23F268A8' "
        "stroke-width='5' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M36 62a21 21 0 0 1 38-6'/%3E%3Cpath d='M76 44v13H63'/%3E"
        "%3Cpath d='M76 76a21 21 0 0 1-38 6'/%3E%3Cpath d='M36 94V81h13'/%3E%3C/g%3E%3C/svg%3E")


def tile_css(strip, tiles, current):
    """One rule per tile: its picture, and the pink ring on the chosen one."""
    out = []
    for option, name in tiles:
        rule = f'background-image:url("{URL}{name}?v={VERSION}")!important;' if name else \
            f'background-image:url("{SPIN}"),linear-gradient(135deg,#3b1537,#1b2a4a)!important;'
        if option == current:
            rule += 'border-color:#F268A8!important;box-shadow:0 0 0 2px #F268A8,0 0 18px rgba(242,104,168,.45)!important;'
        out.append(f'.st-key-{strip} .st-key-{strip}_{option} button{{{rule}}}')
    return '<style class="fs-css">'+'\n'.join(out)+'</style>'


def _tap(key, option):
    import streamlit as st
    st.session_state[key] = option


def picker(name, options, current, labels, group, template=None, pictures=None):
    """The strip. Returns the option just tapped (None if nothing was). name: unique on the page, stable.
    pictures: {option: file name} for options that show another one's picture (the automatic choice)."""
    import streamlit as st
    strip = f'strip_{name}'
    tapped = st.session_state.pop(strip+'_tap', None)     # written by the button's callback, before this run
    tapped = tapped if tapped in options and tapped != current else None
    current = tapped or current
    tiles = [(o, (pictures or {}).get(o) or picture(group, o, template)) for o in options]
    st.markdown(CSS+tile_css(strip, tiles, current), unsafe_allow_html=True)
    with st.container(horizontal=True, key=strip):
        for option, _ in tiles:
            label = labels(option) if callable(labels) else labels.get(option, option)
            st.button(short(option, label), key=f'{strip}_{option}', on_click=_tap, args=(strip+'_tap', option))
    return tapped
