"""4.0: style gallery, posters, Camino and Condominio, head-to-head, last played match, season corrections."""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import classifica_special as cs
import crests
import gallery
import integration as ig
import poster_renderer as pr
import poster_ui
import standings_history as sh
from studio_state import defaults, sanitize_config

LOGO = (ROOT/'assets'/'flamingos_logo.jpg').read_bytes()
PONCARALE = dict(opponent='GSO PONCARALE', our_name='FLAMINGOS', our_side='Ospiti', date='16/01/2027', kickoff='15:00',
                 venue='ORATORIO PONCARALE VIA ROMA - PONCARALE BS', round=14)


class Gallery(unittest.TestCase):
    def test_every_option_has_its_picture(self):
        import atmospheres, frames, layouts, themes, title_fx
        from crt_presets import PRESET_IDS
        missing = [f'{t}/{p}' for t in gallery.SLUG for p in PRESET_IDS if not gallery.picture('preset', p, t)]
        missing += [f'{t}/{p}' for t in layouts.LAYOUTS if t in gallery.SLUG for p in layouts.options(t)
                    if p != 'rotazione' and not gallery.picture('layout', p, t)]
        for group, options in (('atmosphere', atmospheres.ATMOSPHERES), ('decor', atmospheres.DETAILS), ('frame', frames.FRAMES),
                               ('texture', frames.TEXTURES), ('title', title_fx.EFFECTS), ('panel', gallery.PANEL_STYLES),
                               ('theme', themes.CHOICES), ('fenicottero', pr.FLAMINGOS), ('boss', pr.boss_names()), ('special', cs.STYLES)):
            missing += [f'{group}/{o}' for o in options if o not in ('rotazione', 'auto') and not gallery.picture(group, o)]
        self.assertEqual(missing, [], 'python tools/make_thumbs.py')

    def test_static_files_are_served(self):
        self.assertIn('enableStaticServing = true', (ROOT/'.streamlit'/'config.toml').read_text())


class Poster(unittest.TestCase):
    def test_lines(self):
        c = pr.from_match(PONCARALE)
        self.assertEqual((c['home'], c['away'], c['our_side']), ('GSO PONCARALE', 'FLAMINGOS', 'away'))     # home team first
        self.assertEqual(c['date'], 'SABATO 16 GENNAIO / ORE 15:00')
        self.assertEqual(c['place'], 'ORATORIO PONCARALE / VIA ROMA')
        self.assertEqual(c['league'], 'CSI SERIE C / GIRONE D / GIORNATA 14')
        self.assertEqual(pr.date_line('17/12/2026', 'HH:MM'), 'GIOVEDI 17 DICEMBRE')                         # no accents, no made up time
        self.assertTrue(pr.is_christmas('19/12/2026') and not pr.is_christmas('16/01/2027'))

    def test_every_team_of_the_girone_has_a_character(self):
        for slug, (name, _) in crests.TEAMS.items() if hasattr(crests, 'TEAMS') else []:
            self.assertEqual(pr.boss_for(name), slug)
        self.assertEqual(pr.boss_for('AMICI DEL BAR'), 'stemma')

    def test_flamingo_changes_every_round(self):
        kinds = [pr.flamingo_for(n) for n in range(1, 27)]
        self.assertTrue(all(a != b for a, b in zip(kinds, kinds[1:])))
        self.assertEqual(set(kinds), set(pr.FLAMINGOS))

    def test_render(self):
        base = pr.from_match(PONCARALE)
        self.assertEqual(pr.render(base).size, (1080, 1920))
        self.assertEqual(pr.render(dict(base, format='Post 4:5', christmas=True), k=4).size, (540, 675))
        for boss in pr.boss_names():
            pr.render(dict(base, boss=boss, format='Post 4:5'), k=4)
        for kind in pr.FLAMINGOS:
            pr.render(dict(base, flamingo=kind, our_side='home', poll=True, christmas=True), k=4)
        crest = (ROOT/'assets'/'stemmi'/'umc.png').read_bytes()
        for data in (None, crest, b'broken'):                                        # a team without a character
            pr.render(dict(base, boss='stemma', opponent='AMICI DEL BAR'), data, 4)

    def test_choices_go_back_to_automatic_with_the_next_match(self):
        state = poster_ui.clean(None, PONCARALE)
        state.update(boss='pirati', flamingo='nero', format='Post 4:5', poll=True, texts={'date': 'Sabato, orà'})
        kept = poster_ui.clean(state, PONCARALE)
        self.assertEqual((kept['boss'], kept['flamingo'], kept['texts']), ('pirati', 'nero', {'date': 'SABATO, ORA'}))
        self.assertEqual(poster_ui.config(PONCARALE, kept)['date'], 'SABATO, ORA')
        fresh = poster_ui.clean(state, dict(PONCARALE, opponent='SPORTING LENO', date='21/01/2027'))
        self.assertEqual((fresh['boss'], fresh['flamingo'], fresh['texts'], fresh['format'], fresh['poll']),
                         ('auto', 'auto', {}, 'Post 4:5', True))
        self.assertEqual(poster_ui.clean({'for': state['for'], 'boss': '../x', 'format': 3, 'texts': 7}, PONCARALE)['boss'], 'auto')

    def test_christmas_chosen_by_hand_ends_with_christmas(self):
        import themes
        self.assertTrue(themes.expired('natale', '16/01/2027') and themes.expired('halloween', '16/01/2027'))
        self.assertFalse(themes.expired('natale', '19/12/2026') or themes.expired('derby', '16/01/2027') or themes.expired('natale', ''))

    def test_shared(self):
        import shared_store
        self.assertIn('poster', shared_store.SHARE_KEYS)


def table(n):
    config = defaults('Classifica')
    config.update(team_count=n)
    names = ['UMC', 'FC MUSTANGS', 'CASTE UNITED', 'UNITED FLERO', 'GSO PONCARALE', 'SPORTING LENO', 'FLAMINGOS', 'AS ARDENS 2002',
             'PIRATI', 'LIONS 25', 'GALBA F.C.', 'CASTEL MELLA', 'GSO VEROLAN', 'SQUADRA SENZA STEMMA']
    for i in range(n):
        config['standings'][i].update(pos=i+1, team=names[i], pt=30-2*i, g=12, v=9, n=3, p=0, gf=100, gs=20)
    return config


class Special(unittest.TestCase):
    def test_styles_formats_seasons(self):
        for style in ('camino', 'condominio'):
            for season in cs.SEASONS:
                self.assertEqual(cs.render(dict(table(13), special=style), LOGO, 'Post 4:5', season).size, (1080, 1350))
            self.assertEqual(cs.render(dict(table(14), special=style), LOGO, 'Story 9:16', 'natale').size, (1080, 1920))
            cs.render(dict(table(5), special=style, our_team='NESSUNA', show_zones=False), None, 'Post 4:5', 'inverno')

    def test_words_and_season(self):
        self.assertEqual(cs.round_words('GIORNATA 13', 13), 'FINE ANDATA')
        self.assertEqual(cs.round_words('GIORNATA 26', 13), 'FINE CAMPIONATO')
        self.assertEqual(cs.round_words('GIORNATA 14', 13), 'GIORNATA 14')
        self.assertEqual([cs.season(dt.date(*d)) for d in ((2026, 12, 23), (2027, 1, 16), (2027, 4, 1))], ['natale', 'inverno', 'primavera'])

    def test_png_and_config(self):
        import classifica_renderer
        config = sanitize_config('Classifica', dict(table(13), special='camino'))
        self.assertEqual(config['special'], 'camino')
        self.assertEqual(sanitize_config('Classifica', dict(config, special='boh'))['special'], 'schermo')
        self.assertTrue(classifica_renderer.png_bytes(config, LOGO, format='Post 4:5').startswith(b'\x89PNG'))


class NoTypos(unittest.TestCase):
    def test_no_undefined_names(self):
        """A name used but never imported only fails when that line runs: look for them all here."""
        try:
            from pyflakes.api import check
            from pyflakes.reporter import Reporter
        except ImportError:
            self.skipTest('pyflakes not installed')
        import io
        out = io.StringIO()
        for path in ROOT.glob('*.py'):
            check(path.read_text(encoding='utf-8'), path.name, Reporter(out, out))
        self.assertEqual([line for line in out.getvalue().splitlines() if 'undefined name' in line], [])


def game(home, away, a, b, rnd=1):
    return dict(home=home, away=away, score=(a, b), round=rnd, date=dt.date(2026, 10, rnd))


class HeadToHead(unittest.TestCase):
    ROWS = [dict(pos=1, team='UMC', pt=30, gf=9, gs=1), dict(pos=2, team='CASTE UNITED', pt=27, gf=67, gs=36),
            dict(pos=3, team='FC MUSTANGS', pt=27, gf=62, gs=31), dict(pos=4, team='AS ARDENS 2002', pt=19, gf=55, gs=46),
            dict(pos=5, team='FLAMINGOS', pt=19, gf=43, gs=41)]
    GAMES = [game('CASTE UNITED', 'FC MUSTANGS', 3, 5), game('FLAMINGOS', 'AS ARDENS 2002', 3, 0, 2)]

    def test_matches_between_them_come_first(self):
        rows = sh.head_to_head(self.ROWS, self.GAMES)
        self.assertEqual([r['team'] for r in rows], ['UMC', 'FC MUSTANGS', 'CASTE UNITED', 'FLAMINGOS', 'AS ARDENS 2002'])
        self.assertEqual([r['pos'] for r in rows], [1, 2, 3, 4, 5])

    def test_not_met_yet_or_drawn(self):
        self.assertEqual([r['team'] for r in sh.head_to_head(self.ROWS, self.GAMES[1:])][1:3], ['CASTE UNITED', 'FC MUSTANGS'])
        self.assertEqual([r['team'] for r in sh.head_to_head(self.ROWS, [game('FC MUSTANGS', 'CASTE UNITED', 2, 2)])][1:3],
                         ['CASTE UNITED', 'FC MUSTANGS'])
        self.assertEqual(sh.head_to_head(self.ROWS, []), self.ROWS)

    def test_history_uses_it_only_when_asked(self):
        teams = ('A', 'B', 'C')
        games = [game('A', 'B', 1, 0), game('B', 'C', 9, 0, 2), game('C', 'A', 1, 0, 3)]       # A 3, B 3, C 3
        rows = [dict(team=t, pos=i+1, pt=3, g=2, v=1, n=0, p=1, gf=gf, gs=gs) for i, (t, gf, gs) in enumerate(
            (('B', 9, 1), ('A', 1, 1), ('C', 1, 9)))]
        self.assertEqual([h['pos'] for h in sh.positions(games[:1], rows[:0], 'A')], [])
        self.assertEqual(len(sh.positions(games, rows, teams[0], True)), 3)


class LastPlayed(unittest.TestCase):
    TODAY = dt.date(2026, 12, 23)
    PLAYED = dict(home_name='CASTEL MELLA', away_name='FLAMINGOS', our_side='Ospiti', date='19/12/2026', home_score=1, away_score=8,
                  home_scorers='', away_scorers='TEU x4\nBOBBI\nGIANLU\nDEMA\nKEVIN')

    def test_the_ratings_stay_on_the_last_match(self):
        state = {}
        result, _ = ig.fulltime_result(self.PLAYED, today=self.TODAY)
        ig.record(state, result)
        same, back = ig.last_played(self.PLAYED, state[ig.LEDGER], today=self.TODAY)
        self.assertFalse(back); self.assertIs(same, self.PLAYED)
        nxt = dict(self.PLAYED, home_name='GSO PONCARALE', date='16/01/2027', home_score=0, away_score=0, away_scorers='')
        config, back = ig.last_played(nxt, state[ig.LEDGER], today=self.TODAY)
        self.assertTrue(back)
        self.assertEqual((config['home_name'], config['home_score'], config['away_score'], config['date']), ('CASTEL MELLA', 1, 8, '19/12/2026'))
        from figurine_data import goals_by_player
        self.assertEqual(goals_by_player(config)['TEU'], 4)
        csi = [dict(date=dt.date(2026, 12, 19), opp='CASTEL MELLA', home=False, us=8, them=1, round=13)]
        self.assertEqual(ig.match_of(config, dict(round=14, our_name='FLAMINGOS'), csi)['round'], 13)
        self.assertEqual(ig.last_played(nxt, {}, today=self.TODAY), (nxt, False))


class SeasonTable(unittest.TestCase):
    CSI = [dict(date=dt.date(2026, 10, 1), opp='UMC', home=True, us=1, them=3, round=2),
           dict(date=dt.date(2026, 10, 8), opp='PIRATI', home=False, us=4, them=2, round=3)]

    def test_one_edit_keeps_only_that_row(self):
        rows = [dict(g, round=None) for g in self.CSI]
        rows[1].update(us=5)
        kept = ig.corrections(rows, self.CSI, [])
        self.assertEqual([(g['opp'], g['us']) for g in kept], [('PIRATI', 5)])
        fixed = [dict(self.CSI[0], them=4), self.CSI[1]]                     # the site corrects the other one: it arrives
        merged = ig.merge_games(fixed, kept)
        self.assertEqual([(g['opp'], g['us'], g['them']) for g in merged], [('UMC', 1, 4), ('PIRATI', 5, 2)])

    def test_the_site_wins_over_the_full_time_copy(self):
        copy = dict(self.CSI[0], them=2, round=None, source='fulltime')
        self.assertEqual(ig.merge_games(self.CSI, [copy])[0]['them'], 3)
        self.assertEqual(ig.merge_games([], [copy])[0]['them'], 2)
        self.assertEqual(ig.corrections([dict(g, round=None) for g in self.CSI], self.CSI, [copy]), [copy])


if __name__ == '__main__':
    unittest.main()
