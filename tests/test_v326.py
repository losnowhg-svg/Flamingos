"""3.26: pagelle goals, figurine games, the Classifica round, going back to the league, weather of a new match."""
import datetime as dt
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def m(rnd, home, away, score=None, day=1):
    return dict(round=rnd, home=home, away=away, score=score, date=dt.date(2026, 11, day))


class TableRound(unittest.TestCase):
    def test_the_round_just_played(self):
        import standings_history as sh
        matches = [m(10, 'A', 'B', (1, 0)), m(10, 'C', 'D', (2, 2)), m(10, 'E', 'F', None),
                   m(11, 'A', 'C', (3, 1), 2), m(11, 'B', 'D'), m(11, 'E', 'F'),          # one early match of the 11th
                   m(12, 'A', 'E'), m(12, 'B', 'F'), m(12, 'C', 'D')]
        self.assertEqual(sh.table_round(matches), 10)
        self.assertEqual(sh.round_label(matches), 'GIORNATA 10')
        matches[4]['score'] = (0, 0)
        self.assertEqual(sh.round_label(matches), 'GIORNATA 11')
        self.assertEqual(sh.round_label([m(1, 'A', 'B')]), '')
        self.assertEqual(sh.table_round(matches, dt.date(2026, 11, 1)), 10)         # results dated after today wait

    def test_the_whole_real_calendar(self):
        import csi_brescia
        pages = {k: (ROOT/'tests'/'fixtures'/'csi_brescia'/f'{k}.html').read_text() for k in ('classifiche', 'risultati', 'squadre')}
        import standings_history as sh
        page = csi_brescia.read(pages)
        rnd = sh.table_round(page['matches'])
        self.assertIsNotNone(rnd)
        played = {x['round'] for x in page['matches'] if x['score'] is not None}
        self.assertLessEqual(rnd, max(played))


class League(unittest.TestCase):
    def test_a_match_chosen_by_hand_is_reported(self):
        import csi_sync as cs
        site = dict(opponent='FC MUSTANGS', our_side='Ospiti', date='04/12/2026', kickoff='20:30', round=11)
        cup = dict(site, opponent='REAL COPPA', date='02/12/2026')
        self.assertEqual(cs.match_step(cup, site, site, dt.date(2026, 12, 3)), ('other', site))
        self.assertEqual(cs.match_step(site, site, site, dt.date(2026, 12, 3)), ('keep', {}))

    def test_wired(self):
        week = (ROOT/'week_ui.py').read_text()
        self.assertIn("if step in ('hold', 'other') and force == 'match':", week)
        self.assertIn("key='csi_back_league', on_click=_move_on", week)
        self.assertIn("new_table = bool(force is True or", week)
        self.assertIn('def set_table_round(', week)


class Pagelle(unittest.TestCase):
    def test_goals_follow_the_full_time_and_votes_stay_with_their_match(self):
        import figurine_data as fd
        old = {'TEU': {'voto': '8', 'nota': 'super', 'gol': 0}}                   # the old shared format
        ft = dict(our_side='Ospiti', home_name='FC MUSTANGS', away_name='FLAMINGOS', date='04/12/2026',
                  away_scorers="TEU 10'\nTEU 40'")
        goals = fd.goals_by_player(ft)
        self.assertEqual(goals, {'TEU': 2})
        memory = fd.pagelle_memory(old, ft)
        players = [dict(name='TEU'), dict(name='CAVA')]
        rows = fd.pagelle_rows(players, memory, goals)
        self.assertEqual([(r['giocatore'], r['voto'], r['gol']) for r in rows], [('TEU', '', 2), ('CAVA', '', 0)])
        fd.remember(memory, [dict(giocatore='TEU', voto='7.5', nota='', gol=2), dict(giocatore='CAVA', voto='6', nota='', gol=1)], goals)
        self.assertNotIn('gol', memory['rows']['TEU'])                           # same as the Full Time: not stored
        self.assertEqual(memory['rows']['CAVA']['gol'], 1)                       # changed in the table: stored
        rows = fd.pagelle_rows(players, fd.pagelle_memory(memory, ft), {'TEU': 3})   # a scorer added later
        self.assertEqual([(r['voto'], r['gol']) for r in rows], [('7.5', 3), ('6', 1)])
        nxt = dict(ft, home_name='GSO VEROLAN', date='10/12/2026')
        rows = fd.pagelle_rows(players, fd.pagelle_memory(memory, nxt), {})
        self.assertEqual([r['voto'] for r in rows], ['', ''])                    # a new match starts empty
        page = (ROOT/'figurine_ui.py').read_text()
        self.assertIn('fd.pagelle_rows(players, memory, goals)', page)
        self.assertIn('fd.remember(memory, edited, goals)', page)


class Figurine(unittest.TestCase):
    def test_games_of_the_whole_season(self):
        for name in ('figurine_ui.py', 'sequence_ui.py'):
            text = (ROOT/name).read_text()
            self.assertIn('games=season_games()', text, name)
            self.assertNotIn("games=st.session_state.get('season_games')", text, name)


class Weather(unittest.TestCase):
    def test_new_match_never_keeps_the_old_forecast(self):
        week = (ROOT/'week_ui.py').read_text()
        self.assertIn("found = dict(weather='', note='Previsione non arrivata: riprovo tra poco.')", week)


if __name__ == '__main__':
    unittest.main()
