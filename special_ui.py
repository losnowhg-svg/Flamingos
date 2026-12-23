"""4.0: Camino and Condominio inside the Classifica page: preview and downloads (see classifica_special.py)."""
from __future__ import annotations

import hashlib
import io
import json

import classifica_special as cs

NO = 'schermo'
FIELDS = ('special', 'standings', 'team_count', 'our_team', 'group', 'round_label', 'show_zones', 'promo_count', 'playoff_count',
          'promo_label', 'playoff_label')
_READY = {}                     # signature -> JPEG, shared by everybody on this server


def active(config):
    return config.get('special', NO) in cs.STYLES and config.get('special', NO) != NO


def signature(config, logo, format):
    data = json.dumps([{k: config.get(k) for k in FIELDS}, format, cs.season()], sort_keys=True)
    return hashlib.sha256(data.encode()+(logo or b'')).hexdigest()


def shape(config):
    """These two exist as a 4:5 post and a 9:16 story: the square post becomes a 4:5."""
    return 'Story 9:16' if config.get('export_format') == 'Story 9:16' else 'Post 4:5'


def jpeg(config, logo, format=None, width=720):
    format = format or shape(config)
    key = (signature(config, logo, format), width)
    if key not in _READY:
        if len(_READY) > 24:
            _READY.clear()
        image = cs.render(config, logo, format); image.thumbnail((width, 10_000)); out = io.BytesIO()
        image.save(out, 'JPEG', quality=84); _READY[key] = out.getvalue()
    return _READY[key]


def show(config, logo, slot, preview, controls, export):
    """The page's preview (phone and computer) and, in the Esporta section, the two formats in HD."""
    import streamlit as st
    import app_shell
    import share
    picture = jpeg(config, logo)
    with slot:
        st.image(picture, width='stretch')
    if not app_shell.is_phone():
        with preview:
            st.image(picture, width='stretch')
    if not export:
        return
    with controls:
        for i, (format, label) in enumerate((('Post 4:5', 'Post'), ('Story 9:16', 'Storia'))):
            name = f"classifica_{config['special']}_{'post' if format == 'Post 4:5' else 'storia'}.jpg"
            make = lambda format=format: cs.export(config, logo, format, 'jpg')
            st.download_button(f'Scarica {label} in HD', make, file_name=name, mime='image/jpeg', width='stretch', on_click='ignore',
                               type='primary' if i == 0 else 'secondary', key=f'special_{i}', icon=':material/download:')
            share.on_demand(make, name, 'image/jpeg', f'special_{i}', signature(config, logo, format), f'Condividi {label}')
        st.caption('JPG da 2160 px, pronti per WhatsApp e Instagram. Il video resta quello dello stile «Schermo».')
