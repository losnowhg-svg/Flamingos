"""3.21: the table round by round, rebuilt from the girone's results.

- positions():   our place after every round with results (for the Wrapped trend line).
- previous():    where we were before the latest round: the Classifica graphic shows the move
                 from there to now by itself (prev_pos), no number to type.

The table of each round is computed from the matches (3 points a win, 1 a draw), sorted like the
site (points, goal difference, goals scored); whatever the site counts on top of the results
(penalties, forfeits) is carried over as a fixed correction, so the last round equals the real table.
"""
from __future__ import annotations

STATS = ('pt', 'g', 'v', 'n', 'p', 'gf', 'gs')


def _blank():
    return dict.fromkeys(STATS, 0)


def _add(row, scored, conceded):
    row['g'] += 1
    row['gf'] += scored
    row['gs'] += conceded
    if scored > conceded:
        row['v'] += 1
        row['pt'] += 3
    elif scored == conceded:
        row['n'] += 1
        row['pt'] += 1
    else:
        row['p'] += 1


def _team(name, teams):
    from integration import same_team
    return next((t for t in teams if same_team(t, name)), None)


def table(matches, teams, upto=None, correction=None):
    """{team: stats} after the matches with a score up to round `upto` (all if None), plus the correction."""
    out = {t: _blank() for t in teams}
    for m in matches:
        if m.get('score') is None or (upto is not None and (m.get('round') or 0) > upto):
            continue
        home, away = _team(m['home'], teams), _team(m['away'], teams)
        if not home or not away or home == away:
            continue
        _add(out[home], *m['score'])
        _add(out[away], *m['score'][::-1])
    for team, fix in (correction or {}).items():
        for k in STATS:
            out[team][k] += fix.get(k, 0)
    return out


def order(stats, teams, matches=None):
    """Teams sorted like the site: points, goal difference, goals scored, then the site's own order.
    With `matches` the head-to-head comes first between teams level on points (see tied)."""
    rank = {t: i for i, t in enumerate(teams)}
    out = sorted(teams, key=lambda t: (-stats[t]['pt'], -(stats[t]['gf']-stats[t]['gs']), -stats[t]['gf'], rank[t]))
    return out if matches is None else by_results(out, lambda t: stats[t]['pt'], matches)


def tied(group, matches):
    """4.0: teams level on points, sorted by the matches between them: points, then goal difference, then as they were.
    Unchanged if some of them have not met yet."""
    small = table([m for m in matches if m.get('score') is not None and _team(m['home'], group) and _team(m['away'], group)], group)
    met = {frozenset((_team(m['home'], group), _team(m['away'], group))) for m in matches if m.get('score') is not None}
    if any(frozenset((a, b)) not in met for i, a in enumerate(group) for b in group[i+1:]):
        return list(group)
    return sorted(group, key=lambda t: (-small[t]['pt'], -(small[t]['gf']-small[t]['gs'])))


def by_results(teams, points, matches):
    """The table's order with every group of teams level on points sorted by head-to-head."""
    out, i = [], 0
    while i < len(teams):
        j = i
        while j < len(teams) and points(teams[j]) == points(teams[i]):
            j += 1
        out += tied(teams[i:j], matches) if j-i > 1 else [teams[i]]
        i = j
    return out


def head_to_head(rows, matches):
    """4.0: the Classifica rows with the head-to-head between teams level on points, positions renumbered."""
    named = [dict(r) for r in rows if str(r.get('team', '')).strip()]
    if not matches or len({r['team'] for r in named}) != len(named):
        return [dict(r) for r in rows]
    of = {r['team']: r for r in named}
    names = by_results([r['team'] for r in named], lambda t: int(of[t].get('pt') or 0), matches)
    return [dict(of[t], pos=i+1) for i, t in enumerate(names)]


def rounds_played(matches):
    return sorted({m['round'] for m in matches if m.get('score') is not None and m.get('round')})


def positions(matches, rows, ours='FLAMINGOS', head_to_head=False):
    """[{'round', 'pos', 'pt'}] for every round with results; rows: the real table now (site + pending)."""
    teams = [r['team'] for r in rows if str(r.get('team', '')).strip()]
    me = _team(ours, teams)
    if not me:
        return []
    computed = table(matches, teams)
    correction = {t: {k: int(r.get(k) or 0)-computed[t][k] for k in STATS}
                  for t, r in zip(teams, [r for r in rows if str(r.get('team', '')).strip()])}
    correction = {t: fix for t, fix in correction.items() if any(fix.values())}
    if any(fix[k] for fix in correction.values() for k in STATS if k != 'pt'):
        return []                                        # results missing from the list: no reliable history
    out = []
    for rnd in rounds_played(matches):
        stats = table(matches, teams, rnd, correction)
        upto = [m for m in matches if (m.get('round') or 0) <= rnd] if head_to_head else None
        out.append(dict(round=rnd, pos=order(stats, teams, upto).index(me)+1, pt=stats[me]['pt']))
    return out


def previous(history):
    """Our place before the latest round with results (None for the first round)."""
    return history[-2]['pos'] if len(history) >= 2 else None


def table_round(matches, today=None):
    """3.26: the round the table is after: the latest round with at least half of its matches played
    (a single early match of the next round, or a late one of an old round, does not move it)."""
    import datetime as dt
    totals, played = {}, {}
    for m in matches or []:
        rnd = m.get('round')
        if not rnd:
            continue
        totals[rnd] = totals.get(rnd, 0)+1
        if m.get('score') is not None and (today is None or not isinstance(m.get('date'), dt.date) or m['date'] <= today):
            played[rnd] = played.get(rnd, 0)+1
    done = [rnd for rnd, n in played.items() if n*2 >= totals[rnd]]
    return max(done) if done else None


def round_label(matches, today=None):
    rnd = table_round(matches, today)
    return f'GIORNATA {rnd}' if rnd else ''
