"""Shared match panel, transition sequences and the one-click match kit."""
from __future__ import annotations

import copy
import io
import tempfile
import zipfile
from pathlib import Path

import streamlit as st

import renderer as r
from crt_presets import FORMATS, PRESETS, PRESET_IDS, apply_preset, output_image
from studio_state import (CRT_TEMPLATES, DEFAULTS, MODULES, apply_match, defaults,
                          sanitize_config, sanitize_match)
from transitions import TRANSITIONS, TRANSITION_IDS, preview_strip, render_sequence
from ui_utils import progress_with_eta

SLUGS = {'Calendario': 'calendario', 'Matchday Screen': 'matchday', 'Full Time': 'fulltime',
         'Convocati': 'convocati', 'Classifica': 'classifica'}


def apply_sponsor(config):
    """The sponsor is one setting for the whole studio (Settimana > Sponsor)."""
    settings = st.session_state.get('sponsor')
    if settings and 'sponsor_on' in config:
        config.update(sponsor_on=bool(settings.get('on')), sponsor_logo_id=settings.get('logo_id', 'none'),
                      sponsor_name=settings.get('name', ''))
    return config


def current_config(template):
    models = st.session_state.setdefault('studio_models', {})
    if template not in models:
        models[template] = defaults(template)
    import stakes
    return stakes.attach(template, apply_sponsor(sanitize_config(template, models[template])), models)


def resolve_assets(root: Path, template, config, assets):
    """Logo and font bytes for any editor, plus the config with its text style set."""
    config = copy.deepcopy(config)
    default_logo = (root/'assets'/'flamingos_logo.jpg').read_bytes()

    def logo(logo_id):
        if logo_id == 'none':
            return None
        if logo_id in assets and assets[logo_id]['kind'] == 'logo':
            return assets[logo_id]['bytes']
        return default_logo

    if template in ('Matchday Screen', 'Full Time'):
        home, away = logo(config.get('home_logo_id', 'default')), logo(config.get('away_logo_id', 'none'))
    else:
        home, away = logo(config.get('logo_id', 'default')) or default_logo, None
    font = config.get('font_choice')
    font_bytes = None
    if font in assets and assets[font]['kind'] == 'font':
        font_bytes = assets[font]['bytes']
        config['text_style'] = 'Font salvato'
    else:
        from studio_state import BUILTIN_FONTS
        config['text_style'] = font if font in BUILTIN_FONTS else 'Sans Bold'
    return config, home, away, font_bytes


def match_event(match):
    """derby / bigmatch / ultima for the shared match, using standings and CSI calendar."""
    import themes
    from studio_state import matches_from_week
    models = st.session_state.get('studio_models', {})
    standings = models.get('Classifica', {}).get('standings', [])
    matches = st.session_state.get('csi_matches') or []
    try:
        if matches and isinstance(matches[0].get('date'), str):
            matches = matches_from_week({'matches': matches})
    except (ValueError, TypeError, KeyError):
        matches = []
    return themes.auto_event(match, standings, matches)


def apply_match_everywhere(match):
    """Store the shared match and copy it into every editor."""
    import crests
    match = crests.auto_opponent_logo(sanitize_match(match))   # known opponent: its crest, automatically
    st.session_state['shared_match'] = match
    models = st.session_state.setdefault('studio_models', {})
    revisions = st.session_state.setdefault('studio_revisions', {})
    event = match_event(match)
    import themes
    for template in DEFAULTS:
        models[template] = apply_match(template, current_config(template), match, event)
        if themes.expired(models[template].get('theme'), match['date']):     # 4.0: no Christmas on a match in January
            models[template]['theme'] = 'auto'
        revisions[template] = revisions.get(template, 0)+1
        st.session_state.pop('png_'+template, None)
    if st.session_state.get('csi_matches'):                 # 3.26: the round the table is after, not our next one
        import standings_history as sh
        from shared_store import now
        label = sh.round_label(st.session_state['csi_matches'], now().date())
        if label:
            models['Classifica'] = dict(models['Classifica'], round_label=label)
    refresh_opponent_form()
    return match


def season_games():
    """3.26: every played game of the season (CSI results plus the ones added by hand or from the Full Time)."""
    import integration as ig
    import season_stats
    ours = sanitize_match(st.session_state.get('shared_match'))['our_name']
    return ig.merge_games(season_stats.our_games(st.session_state.get('csi_matches') or [], ours),
                          st.session_state.get('season_games') or [])


def rated_match():
    """4.0: (match, Full Time config, moved back?) of the match to rate: this one once played, else the last played."""
    import integration as ig
    import season_stats
    match = sanitize_match(st.session_state.get('shared_match'))
    ours = match['our_name']
    fulltime, back = ig.last_played(current_config('Full Time'), st.session_state.get(ig.LEDGER) or {}, ours)
    if back:
        match = ig.match_of(fulltime, match, season_stats.our_games(st.session_state.get('csi_matches') or [], ours))
    return match, fulltime, back


def refresh_opponent_colors():
    """3.25: the opponent's colours (CSI team cards, else the girone list) into Matchday and Full Time.

    Written again only when the opponent changes, so colours picked by hand in the editor stay."""
    import team_colors
    models = st.session_state.setdefault('studio_models', {})
    revisions = st.session_state.setdefault('studio_revisions', {})
    csi = st.session_state.get('csi_team_colors') or {}
    for template in ('Matchday Screen', 'Full Time'):
        if template not in models:
            continue
        config = models[template]
        name = team_colors.opponent_name(config)
        if config.get('opponent_colors_for', '') == name[:42]:
            continue
        models[template] = dict(config, opponent_colors=team_colors.lookup(name, csi), opponent_colors_for=name[:42])
        revisions[template] = revisions.get(template, 0)+1
        st.session_state.pop('png_'+template, None)


def refresh_opponent_form():
    """3.21: the opponent's last five, place and first leg on the Matchday, from the CSI results."""
    import opponent_form
    refresh_opponent_colors()
    match = sanitize_match(st.session_state.get('shared_match'))
    models = st.session_state.setdefault('studio_models', {})
    if 'Matchday Screen' not in models:
        return
    table = models.get('Classifica') or {}
    rows = table.get('standings', [])[:table.get('team_count', 0)]
    text = opponent_form.encode(opponent_form.form(st.session_state.get('csi_matches') or [], rows,
                                                   match['opponent'], match['our_name'], match['date']))
    config = models['Matchday Screen']
    if config.get('opponent_form', '') != text:
        models['Matchday Screen'] = dict(config, opponent_form=text)
        revisions = st.session_state.setdefault('studio_revisions', {})
        revisions['Matchday Screen'] = revisions.get('Matchday Screen', 0)+1
        st.session_state.pop('png_Matchday Screen', None)


def _figurine_scene(root, template, library, preset_override, scale):
    """Pagelle, Figurina MVP or Album as a sequence scene (3.10)."""
    import figurine_scenes
    import figurine_style
    import figurine_data as fd
    match, fulltime, _ = rated_match()
    squad = st.session_state.get('squad') or library.get('squad') or []
    if not squad:
        from team_looks import OFFICIAL_SQUAD
        squad = [dict(p) for p in OFFICIAL_SQUAD]
    ctx = dict(fulltime=fulltime, round=match.get('round', 0), scorers=st.session_state.get('season_scorers') or [],
               games=season_games(), mvps=st.session_state.get('season_mvps') or [],
               season=fd.season_label(match.get('date')), team=match.get('our_name', 'FLAMINGOS'))
    payload = figurine_scenes.payloads(st.session_state, squad, ctx['mvps'], ctx['scorers'], ctx)[template]
    if payload is None:
        raise ValueError('per i Risultati servono le partite del sito CSI (Settimana, ① Aggiorna dal sito CSI) o la '
                         'pagina Risultati della giornata.' if template == 'Risultati'
                         else 'per le Pagelle dai prima i voti nella pagina Figurine e pagelle.')
    if preset_override in PRESETS:
        style = figurine_style.key_for(preset_override, fulltime)
    else:
        style = st.session_state.get('figurine_style_key') or figurine_style.key_for(figurine_style.FOLLOW, fulltime)
    assets = library.get('assets', {})
    logo_id = match.get('our_logo_id')
    logo = assets[logo_id]['bytes'] if logo_id in assets and assets[logo_id].get('kind') == 'logo' \
        else (root/'assets'/'flamingos_logo.jpg').read_bytes()
    return figurine_scenes.scene(template, payload, logo, scale, style)


REPARTI = 'Reparti'
REPARTI_LABEL = '👥 Presentazione per reparto'


def _reparti_scenes(root, library, preset_override, scale):
    """3.16: the department slides of the Convocati (one screen per department), as sequence scenes."""
    import reparti_renderer as rr
    config, home, _, font_bytes = resolve_assets(root, 'Convocati', current_config('Convocati'), library['assets'])
    if preset_override in PRESETS:
        config = apply_preset(config, preset_override)
    squad = st.session_state.get('squad') or library.get('squad') or []
    scenes = rr.sequence_scenes(config, squad, home, font_bytes, scale)
    if not scenes:
        raise ValueError('per la presentazione per reparto scegli i convocati, con il ruolo, nell\'editor Convocati.')
    return scenes


def _group(root, template, library, preset_override, scale):
    """The screens of one chosen item: one, or one per department."""
    if template == REPARTI:
        return _reparti_scenes(root, library, preset_override, scale)
    return [_scene(root, template, library, preset_override, scale)]


def _label(template):
    import figurine_scenes
    return REPARTI_LABEL if template == REPARTI else figurine_scenes.LABELS.get(template, template)


def _scene(root, template, library, preset_override, scale):
    import figurine_scenes
    if template == REPARTI:                      # where one screen is needed (preview, TV frame): the first department
        return _reparti_scenes(root, library, preset_override, scale)[0]
    if template in figurine_scenes.EXTRA:
        return _figurine_scene(root, template, library, preset_override, scale)
    config, home, away, font_bytes = resolve_assets(root, template, current_config(template), library['assets'])
    if preset_override in PRESETS:
        config = apply_preset(config, preset_override)
    module = MODULES[template]
    return module.scene(config, home, away, font_bytes, scale), module.compose


def sponsor_scene(base_config, scale, font_bytes=None):
    """(prepared, compose) for the sponsor thank-you slide, or None when it is off."""
    import sponsor
    settings = st.session_state.get('sponsor') or {}
    if not (settings.get('on') and settings.get('end_slide', True)):
        return None
    config = dict(base_config, sponsor_on=True, sponsor_logo_id=settings.get('logo_id'), sponsor_name=settings.get('name', ''))
    if not sponsor.active(config):
        return None
    return sponsor.scene(config, None, None, font_bytes, scale), sponsor.compose


def _still(root, template, library, preset_override, format, last=False):
    prepared, compose = _group(root, template, library, preset_override, 1)[-1 if last else 0]
    prepared[0].info['format'] = format     # frames and textures follow the sequence's format
    return output_image(compose(prepared, animated=False), format, 1)


def _department_names(library):
    import reparti_renderer as rr
    squad = st.session_state.get('squad') or library.get('squad') or []
    return [dict(rr.GROUPS)[group].title() for group, _ in rr.slides(current_config('Convocati'), squad)]


def show_sequence(root: Path, library):
    import app_shell
    app_shell.page_title('SEQUENZA VIDEO')
    st.caption('Le grafiche una dopo l\'altra, unite da transizioni retrò: cambio canale, glitch, VHS, pixel, '
               'cerchio, blocchi, tendina, più quelle ✨ a tema (spogliatoio, cronometro, calendario, figurine...). '
               'Ci sono anche Pagelle, Figurina MVP, Album, Risultati e la presentazione per reparto. '
               'Ogni grafica usa i dati e il preset che hai impostato nel suo editor.')
    state = st.session_state.setdefault('sequence', {
        'items': ['Matchday Screen', 'Convocati'], 'transitions': ['spogliatoio'], 'format': 'Story 9:16',
        'hold': 4.0, 'transition_seconds': 1.0, 'fps': 24, 'scale': 2, 'preset': 'own', 'sound': True, 'volume': 80,
        'mockup': False})
    state.setdefault('sound', True); state.setdefault('volume', 80); state.setdefault('mockup', False)
    left, right = st.columns([1.1, 1], gap='large')
    with left:
        count = st.slider('Numero di grafiche', 2, 5, len(state['items']), key='seq_count')
        if st.button('🎲 Transizioni tutte diverse', key='seq_shuffle', width='stretch',
                     help='Sceglie a caso una transizione diversa per ogni passaggio.'):
            import random
            from transitions import VARIED
            state['transitions'] = random.sample(VARIED, min(len(VARIED), max(1, count-1)))
            for i in range(5):
                st.session_state.pop(f'seq_trans_{i}', None)
            st.rerun()
        import figurine_scenes
        from transitions import special_for
        options = tuple(CRT_TEMPLATES)+figurine_scenes.EXTRA+(REPARTI,)
        if st.button('✨ Transizioni a tema', key='seq_special', width='stretch',
                     help='Scelte in base alle schermate vicine: porte dello spogliatoio tra Matchday e Convocati, '
                          'cronometro verso il Full Time, righe che si aggiornano verso la Classifica, pagina del '
                          'calendario, conto alla rovescia verso il Matchday, la carta che si gira verso la figurina '
                          'MVP, lampo olografico, pagina dell\'album, spogliatoio verso la presentazione per reparto.'):
            chosen = [st.session_state.get(f'seq_item_{i}', state['items'][i] if i < len(state['items']) else options[0])
                      for i in range(count)]
            from transitions import themed
            state['transitions'] = themed(chosen)
            for i in range(5):
                st.session_state.pop(f'seq_trans_{i}', None)
            st.rerun()
        items, transitions = [], []
        for i in range(count):
            current = state['items'][i] if i < len(state['items']) else CRT_TEMPLATES[i % len(CRT_TEMPLATES)]
            current = current if current in options else options[0]
            items.append(st.selectbox(f'Grafica {i+1}', options, index=options.index(current), key=f'seq_item_{i}',
                                      format_func=_label))
            if items[-1] == REPARTI:
                names = _department_names(library)
                st.caption(f"{len(names)} {'schermata' if len(names) == 1 else 'schermate'}, una per reparto: "
                           f"{', '.join(names)}. Convocati, ruoli, pose e "
                           'sfondo degli sprite si scelgono nell\'editor Convocati.' if names else
                           'Nessun reparto: scegli i convocati, con il ruolo, nell\'editor Convocati.')
            if i < count-1:
                if i < len(state['transitions']):
                    current = state['transitions'][i]
                else:   # a new step starts with the themed transition that suits the screen before it
                    upcoming = state['items'][i+1] if i+1 < len(state['items']) else ''
                    current = special_for(items[-1], upcoming)
                current = current if current in TRANSITION_IDS else 'channel'
                transitions.append(st.selectbox(f'Transizione {i+1} > {i+2}', TRANSITION_IDS,
                    index=TRANSITION_IDS.index(current), format_func=TRANSITIONS.get, key=f'seq_trans_{i}'))
        state['items'], state['transitions'] = items, transitions
        state['mockup'] = st.toggle('📺 Tutto dentro un vecchio televisore', state['mockup'], key='seq_mockup',
                                    help='La manopola dei canali gira a ogni transizione.')
        with st.expander('Tempi, formato e stile', expanded=False):
            state['format'] = st.selectbox('Formato', FORMATS, index=FORMATS.index(state['format']), key='seq_format')
            state['hold'] = st.slider('Secondi per grafica', 2.0, 8.0, float(state['hold']), .5, key='seq_hold')
            state['transition_seconds'] = st.slider('Durata transizione', .5, 2.0, float(state['transition_seconds']), .1, key='seq_tdur')
            fps_options = (24, 30, 60)
            state['fps'] = st.selectbox('Fotogrammi al secondo', fps_options,
                                        index=fps_options.index(state['fps']) if state['fps'] in fps_options else 0, key='seq_fps')
            state['scale'] = st.selectbox('Risoluzione', (2, 1), index=(2, 1).index(state['scale']),
                format_func=lambda x: '1080 px - Full HD' if x == 2 else '540 px - rapido', key='seq_scale')
            state['sound'] = st.checkbox('Suoni CRT (cambio canale, accensione, glitch, nastro, bip)', state['sound'], key='seq_sound')
            state['music'] = st.checkbox('Musica sotto tutta la sequenza', state.get('music', False), key='seq_music')
            if state['music']:
                import variety
                tracks = list(variety.MUSIC_TRACKS)
                state['music_track'] = st.selectbox('Brano', tracks, index=tracks.index(state.get('music_track', 'auto'))
                                                    if state.get('music_track', 'auto') in tracks else 0,
                                                    format_func=variety.MUSIC_TRACKS.get, key='seq_music_track')
                import music_ui
                if state['music_track'] == 'mio':
                    music_ui.uploader({}, 'seq_my_music_file')
                listen = music_ui.custom_key() if state['music_track'] == 'mio' else state['music_track']
                if listen and state['music_track'] != 'auto' and st.toggle('▶ Ascolta il brano', key='seq_listen'):
                    import music
                    st.audio(music.preview_wav(listen), format='audio/wav')
            if state['sound'] or state['music']:
                state['volume'] = st.slider('Volume', 0, 100, int(state['volume']), key='seq_volume')
            choices = ('own',)+PRESET_IDS
            state['preset'] = st.selectbox('Preset', choices, index=choices.index(state['preset']),
                format_func=lambda x: 'Ognuna il suo preset' if x == 'own' else 'Tutte con '+PRESETS[x]['name'], key='seq_preset')
        screens = count+sum(max(0, len(_department_names(library))-1) for t in items if t == REPARTI)
        total = state['hold']*screens+state['transition_seconds']*(screens-1)
        st.caption(f'Durata totale circa {total:.1f} secondi. Reel e Storie accettano fino a 60 secondi.')
    with right:
        st.markdown('**Anteprima delle transizioni**')
        try:
            if state['mockup']:
                import mockup as tv
                prepared, compose = _scene(root, items[0], library, state['preset'], 1)
                st.image(tv.frame(compose(prepared, 999, False), state['format'], 1, 0), caption='Così appare sul televisore',
                         width='stretch')
            firsts = [_still(root, t, library, state['preset'], state['format']) for t in items]
            lasts = [_still(root, t, library, state['preset'], state['format'], last=True) if t == REPARTI else firsts[i]
                     for i, t in enumerate(items)]
            for i, kind in enumerate(transitions):
                st.image(preview_strip(lasts[i], firsts[i+1], kind, 5, 150),
                         caption=f'{_label(items[i])} > {_label(items[i+1])} / {TRANSITIONS[kind]}', width='stretch')
        except Exception as exc:
            st.error(f'Anteprima non disponibile: {exc}')
        if st.button('Genera video MP4', type='primary', width='stretch', key='seq_render'):
            progress = st.progress(0, text='Preparo le grafiche...')
            try:
                from transitions import expand
                scenes, transitions = expand([_group(root, t, library, state['preset'], state['scale']) for t in items],
                                             transitions)
                closing = sponsor_scene(current_config(items[-1] if items[-1] in CRT_TEMPLATES else 'Full Time'),
                                        state['scale'])
                if closing:
                    scenes.append(closing)
                    transitions = list(transitions)+['channel']
                for prepared, _ in scenes:
                    prepared[0].info['music'] = bool(state.get('music'))
                    if state.get('music_track', 'auto') == 'mio':
                        import music_ui
                        mine = music_ui.custom_key()
                        if mine:
                            prepared[0].info['music_track'] = mine
                    elif state.get('music_track', 'auto') != 'auto':
                        prepared[0].info['music_track'] = state['music_track']
                with tempfile.TemporaryDirectory() as directory:
                    path = Path(directory)/'sequenza.mp4'
                    render_sequence(scenes, transitions, path, state['fps'], state['hold'], state['transition_seconds'],
                                    state['format'], state['scale'],
                                    progress_with_eta(progress),
                                    sound=state['sound'], volume=state['volume']/100, mockup=state['mockup'])
                    st.session_state['sequence_video'] = path.read_bytes()
            except Exception as exc:
                st.error(f'Video non generato: {exc}')
            finally:
                progress.empty()
        video = st.session_state.get('sequence_video')
        if video:
            st.video(video)
            st.download_button('Scarica MP4', video, file_name='flamingos_sequenza.mp4', mime='video/mp4', width='stretch')
            import share
            share.button(video, 'flamingos_sequenza.mp4', 'video/mp4')


def show_kit(root: Path, library):
    st.subheader('KIT PARTITA')
    st.caption('Tutte le grafiche della settimana in un file ZIP, pronte da pubblicare. Usano i dati della Partita della settimana e le modifiche fatte negli editor.')
    a, b = st.columns([2, 1])
    chosen = a.multiselect('Grafiche', ['Locandina', *CRT_TEMPLATES],
                           default=['Matchday Screen', 'Convocati', 'Classifica'], key='kit_items')
    format = b.selectbox('Formato post', FORMATS, index=1, key='kit_format')
    if st.button('Crea kit ZIP', key='kit_build', width='stretch', disabled=not chosen):
        progress = st.progress(0, text='Creo le grafiche...')
        buffer = io.BytesIO()
        try:
            with zipfile.ZipFile(buffer, 'w', zipfile.ZIP_DEFLATED) as archive:
                for i, template in enumerate(chosen):
                    if template == 'Locandina':                      # 4.0: the poster, story and post
                        import poster_renderer, poster_ui
                        for kind in poster_renderer.FORMATS:
                            poster = poster_ui.week_config(kind)
                            crest = poster_ui.crest_bytes(library) if poster['boss'] == 'stemma' else None
                            archive.writestr(f'{i+1:02d}_'+poster_ui.file_name(poster, 'jpg'),
                                             poster_renderer.export(poster, crest, 'jpg'))
                        continue
                    config, home, away, font_bytes = resolve_assets(root, template, current_config(template), library['assets'])
                    data = MODULES[template].png_bytes(config, home, away, font_bytes, format, 2, 2)
                    archive.writestr(f'{i+1:02d}_flamingos_{SLUGS[template]}.png', data)
                    progress.progress((i+1)/len(chosen), text=f'{template} pronto')
            st.session_state['kit_zip'] = buffer.getvalue()
        except Exception as exc:
            st.error(f'Kit non creato: {exc}')
        finally:
            progress.empty()
    if st.session_state.get('kit_zip'):
        st.download_button('Scarica kit ZIP', st.session_state['kit_zip'], file_name='flamingos_kit_partita.zip',
                           mime='application/zip', type='primary', width='stretch')
