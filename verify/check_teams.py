import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import sys, json, re, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
DATA = sys.argv[1] if len(sys.argv) > 1 else f'{H}/w/data.json'; PIDS = sys.argv[2] if len(sys.argv) > 2 else f'{H}/pids.json'
d = json.load(open(DATA)); pids = json.load(open(PIDS))['pids']
EV = {k: [tuple(x) for x in v] for k, v in json.load(open(f'{H}/check/team_evidence.json')).items()}
SKIP = ('vs', 'tdr', 'otr', 'otpb', 'tdpb', 'ttr', 'tm10', 'thc')
TEAMS = sorted({q['tm'] for q in d['qs'] if q['tm']}, key=len, reverse=True)
CUR = d['season']
def window(t):
    m = re.search(r'from (\d{4}) to (\d{4})', t)
    if m: return int(m[1]), int(m[2])
    m = re.search(r'on the (\d{4}) ', t)
    if m: return int(m[1]), int(m[1])
    m = re.search(r'in the (\d{4})s', t)
    if m: return int(m[1]), int(m[1]) + 9
    if 'this season' in t: return CUR, CUR
    m = re.search(r'\((\d{4}) on\)|since (\d{4})', t)
    if m: return int(m[1] or m[2]), CUR
    return 1920, CUR
flags = []; checked = 0; unver = 0
for q in d['qs']:
    k = q['k']
    if k.startswith(SKIP): continue
    teams = [q['tm']] if q['tm'] else ([t for t in TEAMS if t in q['t']] if k in ('riv', 'riv2') else [])
    if not teams: continue
    lo, hi = window(q['t'])
    if hi < 1999: continue        # 1980 to 1998: only the roster files cover it
    for ai in q['a']:
        p = canon(pids[ai]); ev = EV.get(p, [])
        for tm in teams:
            ok = any(t == tm and lo - (1 if k in ('tsn','sb','hcp') else 0) <= y <= hi + (1 if k in ('tsn','sb','hcp') else 0) for y, t, s in ev)
            checked += 1
            if ok: continue
            if lo < 1999 and not any(y >= 1999 for y, t, s in ev if t == tm):
                # a pre-1999 player can't be checked here
                yrs = P.get(p, {}).get('rookie_season') or ''
                unver += 1; continue
            flags.append({'id': q['id'], 't': q['t'], 'k': k, 'pid': p, 'name': nm(p), 'team': tm, 'ev': sorted({(y, t) for y, t, s in ev})[-8:]})
json.dump(flags, open(f'{H}/check/team_flags.json', 'w'), indent=0)
print('answer-team pairs checked', checked, 'pre-1999 unverifiable', unver, 'flagged', len(flags))
c = collections.Counter(f['k'] for f in flags); print(c.most_common(40))
