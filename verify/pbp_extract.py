# Streams one season of nflverse play-by-play and writes per player-game event totals (third source for checks).
import csv, gzip, io, sys, urllib.request, os, ssl, collections
Y = int(sys.argv[1]); OUT = sys.argv[2]
_ca = [c for c in (os.environ.get('SSL_CERT_FILE'), os.environ.get('REQUESTS_CA_BUNDLE'), os.path.expanduser('~/.ccr/ca-bundle.crt')) if c and os.path.exists(c)]
ctx = ssl.create_default_context(cafile=_ca[0] if _ca else None)   # the system's certificates where no bundle file is set (GitHub's computers)
url = f'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{Y}.csv.gz'
g = collections.defaultdict(lambda: collections.Counter())   # (game_id, pid, team) -> counts
meta = {}; names = {}
def f(x):
    try: return float(x)
    except: return 0.0
def add(gid, pid, team, k, v=1):
    if pid and pid != 'NA': g[(gid, pid, team)][k] += v
with urllib.request.urlopen(url, context=ctx) as r:
    rd = csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding='utf-8'))
    for p in rd:
        gid = p['game_id']; pos = p['posteam']; de = p['defteam']
        if gid not in meta: meta[gid] = (p['season_type'], p['week'], p['game_date'], p['home_team'], p['away_team'])
        for c in ('passer_player','rusher_player','receiver_player','td_player','interception_player','sack_player','half_sack_1_player','half_sack_2_player','kicker_player','fumble_recovery_1_player','kickoff_returner_player','punt_returner_player','forced_fumble_player_1_player','forced_fumble_player_2_player','punter_player'):
            if p.get(c + '_id') not in (None, '', 'NA'): names[p[c + '_id']] = p.get(c + '_name', '')
        pt = p['play_type']
        if p['passer_player_id'] not in ('', 'NA') and p.get('sack') != '1':
            add(gid, p['passer_player_id'], pos, 'pyd', f(p['passing_yards'])); add(gid, p['passer_player_id'], pos, 'patt')
            if p['pass_touchdown'] == '1': add(gid, p['passer_player_id'], pos, 'ptd')
            if p['interception'] == '1': add(gid, p['passer_player_id'], pos, 'pint')
        if p['rusher_player_id'] not in ('', 'NA'):
            add(gid, p['rusher_player_id'], pos, 'ryd', f(p['rushing_yards'])); add(gid, p['rusher_player_id'], pos, 'car')
        if p['receiver_player_id'] not in ('', 'NA') and p['complete_pass'] == '1':
            add(gid, p['receiver_player_id'], pos, 'recyd', f(p['receiving_yards'])); add(gid, p['receiver_player_id'], pos, 'rec')
        if p['touchdown'] == '1' and p['td_player_id'] not in ('', 'NA'):
            tdt = p['td_team']
            if tdt == pos and pt in ('pass', 'run', 'qb_kneel', 'qb_spike') and p['interception'] != '1' and p['fumble_lost'] != '1':
                kind = 'rectd' if p['pass_touchdown'] == '1' else ('rtd' if p['rush_touchdown'] == '1' else 'otd')
            elif pt in ('kickoff', 'punt') or p.get('special_teams_play') == '1' or pt in ('field_goal', 'extra_point'):
                kind = 'sttd'   # return, blocked kick or fumble on a kick
            else:
                kind = 'dtd' if tdt == de else 'otd'
            add(gid, p['td_player_id'], tdt, kind)
            if kind == 'dtd': add(gid, p['td_player_id'], tdt, 'dtd_int' if p['interception'] == '1' else 'dtd_fum')
        if p['interception'] == '1': add(gid, p['interception_player_id'], de, 'di')
        if p.get('sack') == '1':
            if p['sack_player_id'] not in ('', 'NA'): add(gid, p['sack_player_id'], de, 'sk', 1)
            for c in ('half_sack_1_player_id', 'half_sack_2_player_id'):
                if p.get(c) not in (None, '', 'NA'): add(gid, p[c], de, 'sk', 0.5)
        for c in ('forced_fumble_player_1_player_id', 'forced_fumble_player_2_player_id'):
            if p.get(c) not in (None, '', 'NA'):
                tm = p.get(c.replace('player_id', 'team')) or de
                add(gid, p[c], tm, 'ff')
        if pt == 'field_goal' and p['field_goal_result'] == 'made':
            add(gid, p['kicker_player_id'], pos, 'fgm'); add(gid, p['kicker_player_id'], pos, 'fglong_max', 0)
            k = g[(gid, p['kicker_player_id'], pos)]; k['fglong'] = max(k['fglong'], f(p['kick_distance']))
            if f(p['kick_distance']) >= 50: k['fg50'] += 1
with open(OUT, 'w', newline='') as fo:
    w = csv.writer(fo)
    keys = ['pyd','patt','ptd','pint','ryd','car','recyd','rec','rectd','rtd','otd','sttd','dtd','dtd_int','dtd_fum','di','sk','ff','fgm','fglong','fg50']
    w.writerow(['season','game_id','season_type','week','date','home','away','pid','name','team'] + keys)
    for (gid, pid, tm), c in g.items():
        st, wk, dt, h, a = meta[gid]
        w.writerow([Y, gid, st, wk, dt, h, a, pid, names.get(pid, ''), tm] + [c.get(k, 0) for k in keys])
print(Y, len(g))
