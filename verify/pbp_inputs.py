# Stand-in season and weekly files where the stat columns that play-by-play covers are recomputed from play-by-play.
import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import csv, sys, os, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pbp_load import load
W, OUT = sys.argv[1], sys.argv[2]
R = load()
COLS = {'passing_yards':'pyd','passing_tds':'ptd','passing_interceptions':'pint','attempts':'patt','carries':'car','rushing_yards':'ryd','rushing_tds':'rtd',
        'receptions':'rec','receiving_yards':'recyd','receiving_tds':'rectd','def_sacks':'sk','def_interceptions':'di','def_tds':'dtd','fg_made':'fgm','def_fumbles_forced':'ff'}
sea = collections.defaultdict(collections.Counter); team = {}; name = {}
wk = collections.defaultdict(collections.Counter); wmeta = {}
for r in R:
    st = 'reg' if r['season_type'] == 'REG' else 'post'
    k = (st, r['season'], r['pid']); c = sea[k]
    for col, x in COLS.items(): c[col] += r[x]
    c['fg_long'] = max(c['fg_long'], r['fglong']); team.setdefault(k, r['team']); name[r['pid']] = r['name']
    wkk = (r['season'], int(float(r['week'])), r['season_type'], r['pid']); w = wk[wkk]
    for col, x in COLS.items(): w[col] += r[x]
    opp = r['away'] if r['team'] == r['home'] else r['home']
    wmeta[wkk] = (r['team'], opp)
for fn in glob.glob(f'{W}/reg_*.csv') + glob.glob(f'{W}/post_*.csv'):
    b = os.path.basename(fn); st, y = b[:-4].split('_'); y = int(y)
    rd = csv.DictReader(open(fn, encoding='utf-8')); rows = list(rd); seen = set()
    with open(f'{OUT}/{b}', 'w', newline='', encoding='utf-8') as fo:
        w = csv.DictWriter(fo, fieldnames=rd.fieldnames); w.writeheader()
        for r in rows:
            k = (st, y, r['player_id']); seen.add(k)
            if k in sea:
                for col in COLS:
                    if col in r: r[col] = sea[k][col]
                if 'fg_long' in r and sea[k]['fg_long']: r['fg_long'] = sea[k]['fg_long']
            elif y >= 1999:
                for col in COLS:
                    if col in r: r[col] = 0
            w.writerow(r)
        for k, c in sea.items():
            if k[0] == st and k[1] == y and k not in seen and any(c[x] for x in ('passing_yards','rushing_yards','receiving_yards','def_sacks','def_interceptions','def_tds','fg_made')):
                r = {f: '' for f in rd.fieldnames}; r.update(player_id=k[2], player_display_name=name.get(k[2], ''), player_name=name.get(k[2], ''), season=y, season_type=st.upper(), recent_team=team[k], games=1)
                for col in COLS:
                    if col in r: r[col] = c[col]
                w.writerow(r)
rd = csv.DictReader(open(f'{W}/weekly_all.csv', encoding='utf-8')); seen = set()
WCOL = [c for c in COLS if c in rd.fieldnames]
with open(f'{OUT}/weekly_all.csv', 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, fieldnames=rd.fieldnames); w.writeheader()
    for r in rd:
        k = (int(r['season']), int(float(r['week'])), r['season_type'], r['player_id']); seen.add(k)
        if k in wk:
            for col in WCOL: r[col] = wk[k][col]
        else:
            for col in WCOL: r[col] = 0
        w.writerow(r)
    for k, c in wk.items():
        if k in seen: continue
        if not any(c[x] for x in ('passing_yards','rushing_yards','receiving_yards','def_sacks','def_interceptions','def_tds','fg_made','receiving_tds','rushing_tds')): continue
        tm, opp = wmeta[k]
        r = {f: '' for f in rd.fieldnames}; r.update(player_id=k[3], player_display_name=name.get(k[3], ''), season=k[0], week=k[1], season_type=k[2], recent_team=tm, team=tm, opponent_team=opp)
        for col in WCOL: r[col] = c[col]
        w.writerow(r)
print('done')
