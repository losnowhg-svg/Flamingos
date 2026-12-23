"""4.0: the "Locandina" page: this week's fighting-game poster, already filled in.

What the user picks is kept in st.session_state['poster'] and goes back to automatic (opponent's character, flamingo of
the round, texts) when the match changes; format and room for the poll stay.
"""
from __future__ import annotations

import hashlib
import json

import poster_renderer as pr

STATE = 'poster'
AUTO = 'auto'
TEXTS = (('round', 'Giornata', 24), ('date', 'Data e ora', 40), ('place', 'Campo', 60), ('league', 'Campionato', 60))
FORMAT_LABELS = {'Storia 9:16': 'Storia', 'Post 4:5': 'Post'}
CHRISTMAS = {AUTO: 'Da sola nel periodo', 'si': 'Sempre', 'no': 'Mai'}


def _match():
    import streamlit as st
    from studio_state import sanitize_match
    return sanitize_match(st.session_state.get('shared_match'))


def clean(state, match):
    """The stored choices, made safe; back to automatic when they belong to another match."""
    state = state if isinstance(state, dict) else {}
    sig = '|'.join(str(match.get(k, '')) for k in ('opponent', 'date', 'our_side'))
    out = {'for': sig, 'format': state.get('format') if state.get('format') in pr.FORMATS else 'Storia 9:16',
           'poll': state.get('poll') is True, 'boss': AUTO, 'flamingo': AUTO, 'christmas': AUTO, 'texts': {}}
    if state.get('for') == sig:
        if state.get('boss') in pr.boss_names() or state.get('boss') == 'stemma':
            out['boss'] = state['boss']
        if state.get('flamingo') in pr.FLAMINGOS:
            out['flamingo'] = state['flamingo']
        if state.get('christmas') in CHRISTMAS:
            out['christmas'] = state['christmas']
        texts = state.get('texts') if isinstance(state.get('texts'), dict) else {}
        out['texts'] = {k: pr.plain(texts[k])[:n] for k, _, n in TEXTS if isinstance(texts.get(k), str)}
    return out


def config(match, state, group='GIRONE D / SERIE C'):
    """What poster_renderer.render needs: the week's match plus the choices made here."""
    out = pr.from_match(match, group)
    out.update(format=state['format'], poll=state['poll'], **state['texts'])
    if state['boss'] != AUTO: out['boss'] = state['boss']
    if state['flamingo'] != AUTO: out['flamingo'] = state['flamingo']
    if state['christmas'] != AUTO: out['christmas'] = state['christmas'] == 'si'
    return out


def week_config(format=None):
    """This week's poster as it is now (Home, kit)."""
    import streamlit as st
    from sequence_ui import current_config
    match = _match(); state = clean(st.session_state.get(STATE), match)
    out = config(match, state, current_config('Classifica').get('group') or '')
    if format:
        out['format'] = format
    return out


def crest_bytes(library, match=None):
    """The opponent's crest, only for a team without its own character."""
    match = match or _match()
    asset = library['assets'].get(match.get('opponent_logo_id') or '')
    return asset['bytes'] if asset and asset.get('kind') == 'logo' else None


def signature(config, crest):
    return hashlib.sha256(json.dumps(config, sort_keys=True).encode()+(crest or b'')).hexdigest()


_READY = {}                     # signature + size -> JPEG, shared by everybody on this server


def jpeg(config, crest, width=540):
    """A light preview of the poster."""
    import io
    key = (signature(config, crest), width)
    if key not in _READY:
        if len(_READY) > 40:
            _READY.clear()
        image = pr.render(config, crest, 4)
        if image.width > width:
            image.thumbnail((width, 10_000))
        out = io.BytesIO(); image.save(out, 'JPEG', quality=84); _READY[key] = out.getvalue()
    return _READY[key]


def file_name(config, kind):
    slug = ''.join(c if c.isalnum() else '_' for c in config['opponent'].lower()).strip('_') or 'partita'
    return f"locandina_{slug}_{'storia' if config['format'].startswith('Storia') else 'post'}.{kind}"


def show_poster(root, library):
    import streamlit as st
    import app_shell
    import gallery
    from sequence_ui import current_config
    app_shell.page_title('LOCANDINA', 'La sfida della settimana in stile picchiaduro: avversario, data, ora e campo arrivano dalla partita.')
    match = _match(); state = clean(st.session_state.get(STATE), match)
    group = current_config('Classifica').get('group') or ''
    auto = pr.from_match(match, group)
    slot = st.container(key='mobile_preview')
    controls, preview = st.columns([1.1, 1], gap='large')
    with controls:
        formats = list(pr.FORMATS)
        state['format'] = st.segmented_control('Formato', formats, default=state['format'], format_func=FORMAT_LABELS.get,
                                               key='poster_format', label_visibility='collapsed') or state['format']
        st.markdown('**Il nostro fenicottero**')
        names = {AUTO: 'Cambia da solo', **pr.FLAMINGOS}
        tapped = gallery.picker('poster_flamingo', list(names), state['flamingo'], names, 'fenicottero',
                                pictures={AUTO: gallery.picture('fenicottero', auto['flamingo'])})
        state['flamingo'] = tapped or state['flamingo']
        if state['flamingo'] == AUTO:
            st.caption(f'A ogni giornata uno diverso: ora «{pr.FLAMINGOS[auto["flamingo"]]}».')
        st.markdown('**Il loro personaggio**')
        bosses = {AUTO: 'Il loro', **pr.boss_names()}
        tapped = gallery.picker('poster_boss', list(bosses), state['boss'], bosses, 'boss',
                                pictures={AUTO: gallery.picture('boss', auto['boss'])})
        state['boss'] = tapped or state['boss']
        if auto['boss'] == 'stemma':
            st.caption('Questa squadra non ha ancora un personaggio: al suo posto c\'è lo stemma in pixel.')
        if state['format'].startswith('Storia'):
            state['poll'] = st.toggle('Lascia lo spazio per il sondaggio', state['poll'], key='poster_poll',
                                      help='In alto, dalla parte dell\'avversario: il personaggio si abbassa.')
        with st.expander('Scritte e Natale', icon=':material/edit:'):
            for key, label, limit in TEXTS:
                value = st.text_input(label, state['texts'].get(key, auto[key]), max_chars=limit,
                                      key=f"poster_{key}_{hashlib.md5((state['for']+auto[key]).encode()).hexdigest()[:8]}")
                value = pr.plain(value)
                if value != auto[key]:
                    state['texts'][key] = value
                else:
                    state['texts'].pop(key, None)
            state['christmas'] = st.selectbox('Neve, lucine e cappello', list(CHRISTMAS), format_func=CHRISTMAS.get,
                                              index=list(CHRISTMAS).index(state['christmas']), key='poster_christmas')
            st.caption('Solo informazioni: squadre, giornata, data, ora e campo.')
    st.session_state[STATE] = state
    final = config(match, state, group)
    crest = crest_bytes(library, match) if final['boss'] == 'stemma' else None
    picture = jpeg(final, crest)
    with slot:
        st.image(picture, width='stretch')
    if not app_shell.is_phone():
        with preview:
            st.image(picture, width='stretch')
    with controls:
        a, b = st.columns(2)
        a.download_button('Scarica JPG', lambda: pr.export(final, crest, 'jpg'), file_name=file_name(final, 'jpg'), type='primary',
                          mime='image/jpeg', width='stretch', key='poster_jpg', on_click='ignore', icon=':material/download:')
        b.download_button('Scarica PNG', lambda: pr.export(final, crest, 'png'), file_name=file_name(final, 'png'),
                          mime='image/png', width='stretch', key='poster_png', on_click='ignore', icon=':material/image:')
        import share
        share.on_demand(lambda: pr.export(final, crest, 'jpg'), file_name(final, 'jpg'), 'image/jpeg', 'poster', signature(final, crest))
        st.caption('Tutte e due in HD (2160 px). Il JPG è più leggero: va bene per WhatsApp e Instagram.')
