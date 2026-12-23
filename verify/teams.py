# Team-membership check: every answer to a team question needs independent evidence the player was with that team in the window.
import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import sys, csv, json, re, glob, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
src = open(f'{H}/build_copy.py').read()
exec(src[src.index('TEAM = {'):src.index('def f(x)')])   # TEAM, PFR, norm, fr from the build
EV = collections.defaultdict(set)    # gsis -> {(season, franchise, source)}
for fn in glob.glob(f'{H}/pbpx/x*.csv'):
    for r in csv.DictReader(open(fn)):
        y = int(r['season']); t = fr(r['team'], y)
        if t: EV[r['pid']].add((y, t, 'pbp'))
for fn in glob.glob(f'{H}/src/rw/r*.csv'):
    for r in csv.DictReader(open(fn, encoding='utf-8')):
        y = int(r['season']); t = fr(r['team'], y)
        if t and r['gsis_id']: EV[r['gsis_id']].add((y, t, 'wkroster'))
for fn in glob.glob(f'{H}/src/sc/s*.csv'):
    for r in csv.DictReader(open(fn, encoding='utf-8')):
        g = PFR2G.get(r['pfr_player_id']); y = int(r['season']); t = fr(r['team'], y)
        if g and t: EV[g].add((y, t, 'snaps'))
for fn in ['advstats_season_def.csv', 'advstats_season_pass.csv', 'advstats_season_rush.csv', 'advstats_season_rec.csv']:
    for r in csv.DictReader(open(f'{H}/src/{fn}', encoding='utf-8')):
        g = PFR2G.get(r.get('pfr_id') or r.get('pfr_player_id') or ''); y = int(r['season']); t = fr(r.get('tm') or r.get('team') or '', y)
        if g and t: EV[g].add((y, t, 'pfr'))
json.dump({k: sorted(v) for k, v in EV.items()}, open(f'{H}/check/team_evidence.json', 'w'))
print('players with evidence', len(EV))
