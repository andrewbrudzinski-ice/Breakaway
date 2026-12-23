# Builds stand-in reg_/post_ season files and a weekly file from nflverse's older player_stats release
import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

# (the nflfastR pipeline), so build_data.py can be rerun on an independent stat computation and compared.
import csv, sys, os, collections
SRC, OUT, Y1 = sys.argv[1], sys.argv[2], int(sys.argv[3])
REGHDR = next(csv.reader(open(sys.argv[4])))  # header of a current reg_ file
def rows(f): return csv.DictReader(open(os.path.join(SRC, f), encoding='utf-8'))
MAP_OFF = {'interceptions': 'passing_interceptions', 'sacks': 'sacks_suffered', 'sack_yards': 'sack_yards_lost'}
seas = collections.defaultdict(dict)   # (y, type, pid) -> row
NONSUM = {'season','season_type','player_id','player_name','player_display_name','position','position_group','headshot_url','team','recent_team','fg_long','fg_pct','pat_pct','fg_made_list','fg_missed_list','fg_blocked_list','fg_made_distance','fg_missed_distance','fg_blocked_distance','gwfg_distance_list'}
def put(key, r, mp={}, add=False):
    d = seas[key]
    for k, v in r.items():
        k2 = mp.get(k, k)
        if add and k2 in d and k2 not in NONSUM and k2 != 'games':
            try: d[k2] = str(float(d[k2] or 0) + float(v or 0)); continue
            except: pass
        if add and k2 == 'games':
            try: d['games'] = str(float(d.get('games') or 0) + float(v or 0)); continue
            except: pass
        if add and k2 == 'fg_long':
            try: d[k2] = str(max(float(d.get(k2) or 0), float(v or 0))); continue
            except: pass
        k2 = mp.get(k, k)
        if k2 in ('games',):
            try: d['games'] = str(max(float(d.get('games') or 0), float(v or 0)))
            except: pass
        elif k2 == 'team':
            d.setdefault('recent_team', v)
        elif v not in ('', 'NA') or k2 not in d: d[k2] = v
for r in rows('player_stats_season.csv'):
    if r['season_type'] in ('REG', 'POST'): put((int(r['season']), r['season_type'], r['player_id']), r, MAP_OFF)
for f in ('player_stats_def_season.csv', 'player_stats_kicking_season.csv'):
    part = collections.defaultdict(dict)
    for r in rows(f):
        if r['season_type'] not in ('REG', 'POST'): continue
        k = (int(r['season']), r['season_type'], r['player_id'])
        if k in part:   # traded player: one row per team, add them up
            for c, v in r.items():
                if c in NONSUM: continue
                try: part[k][c] = str((float(part[k][c] or 0) if c != 'fg_long' else 0) + float(v or 0)) if c != 'fg_long' else str(max(float(part[k][c] or 0), float(v or 0)))
                except: pass
        else: part[k] = dict(r)
    for k, r in part.items(): put(k, r)
out = {}
for (y, t, pid), d in seas.items():
    if y > Y1: continue
    fn = f"{'reg' if t == 'REG' else 'post'}_{y}.csv"
    if fn not in out:
        fo = open(os.path.join(OUT, fn), 'w', newline='', encoding='utf-8'); w = csv.DictWriter(fo, fieldnames=REGHDR, extrasaction='ignore'); w.writeheader(); out[fn] = (fo, w)
    out[fn][1].writerow({k: d.get(k, '') for k in REGHDR})
for fo, w in out.values(): fo.close()
KEEP = ['player_id','player_display_name','position','position_group','season','week','season_type','recent_team','team','opponent_team',
        'passing_yards','passing_tds','rushing_yards','rushing_tds','receptions','receiving_yards','receiving_tds',
        'def_sacks','def_interceptions','fg_made','special_teams_tds','def_tds']
wk = collections.defaultdict(dict)
for f in ('player_stats.csv', 'player_stats_def.csv', 'player_stats_kicking.csv'):
    for r in rows(f):
        y = int(r['season'])
        if y > Y1: continue
        k = (y, int(r['week']), r['season_type'], r['player_id']); d = wk[k]
        tm = r.get('recent_team') or r.get('team')
        if tm: d.setdefault('recent_team', tm); d.setdefault('team', tm)
        for c in KEEP:
            v = r.get(c)
            if v not in (None, '', 'NA') and c not in ('recent_team', 'team'): d.setdefault(c, v)
with open(os.path.join(OUT, 'weekly_legacy.csv'), 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, fieldnames=KEEP); w.writeheader()
    for d in wk.values(): w.writerow({c: d.get(c, '') for c in KEEP})
print('season files', len(out), 'weekly rows', len(wk))
