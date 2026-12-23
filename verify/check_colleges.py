# College check: every answer's school must be backed by a second source (draft picks or combine from PFR, or NFL weekly rosters).
import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import sys, csv, json, re, glob, collections, unicodedata
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
src = open(f'{H}/build_copy.py').read(); exec(src[src.index('TEAM = {'):src.index('def f(x)')]); exec(src[src.index('COLFIX = {'):src.index('def colleges')])
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else f'{H}/w/data.json')); pids = json.load(open(sys.argv[2] if len(sys.argv) > 2 else f'{H}/pids.json'))['pids']
def cn(c):
    c = (c or '').replace('&amp;', '&').strip(); c = COLFIX.get(c, c)
    s = norm(c).replace(' university', '').replace('university of ', '')
    s = re.sub(r'\bst\b', 'state', s); s = s.replace('state state', 'state')
    return s
ALIAS = {'miami fla':'miami','miami fl':'miami','southern california':'usc','brigham young':'byu','central florida':'ucf','louisiana state':'lsu','mississippi':'ole miss','texas christian':'tcu','southern methodist':'smu','north carolina state':'nc state','nc state':'nc state','n c state':'nc state','alabama birmingham':'uab','nevada las vegas':'unlv','pittsburgh':'pitt','ucla':'ucla','california los angeles':'ucla'}
def C(c): s = cn(c); return ALIAS.get(s, s)
OTHER = collections.defaultdict(set)   # gsis -> colleges from other sources
for r in csv.DictReader(open(f'{H}/w/draft_picks.csv', encoding='utf-8')):
    g = r.get('gsis_id') or PFR2G.get(r.get('pfr_player_id', ''), '')
    if g and r.get('college'): OTHER[g].add(('draft', C(r['college'])))
for r in csv.DictReader(open(f'{H}/w/combine.csv', encoding='utf-8')):
    g = PFR2G.get(r.get('pfr_id', ''), '')
    if g and r.get('school'): OTHER[g].add(('combine', C(r['school'])))
for fn in glob.glob(f'{H}/src/rw/r*.csv'):
    for r in csv.DictReader(open(fn, encoding='utf-8')):
        if r['gsis_id'] and r['college']: OTHER[r['gsis_id']].add(('rosters', C(r['college'])))
flags = []; checked = nosrc = ok = 0
for q in d['qs']:
    if q['c'] != 'col' or q['k'] == 'mic': continue
    m = re.search(r'(?:college at|college football at) (.+?)(?: \(\d{4} on\))?$', q['t'])
    if not m: continue
    want = C(m[1])
    for ai in q['a']:
        p = canon(pids[ai]); oth = OTHER.get(p, set()); checked += 1
        if not oth: nosrc += 1; continue
        if any(want == c or want in c or c in want for s, c in oth): ok += 1; continue
        flags.append({'q': q['t'], 'k': q['k'], 'name': nm(p), 'pid': p, 'nflverse_players': P.get(p, {}).get('college_name'), 'other': sorted(oth)})
json.dump(flags, open(f'{H}/check/college_flags.json', 'w'), indent=0)
print('checked', checked, 'confirmed', ok, 'no second source', nosrc, 'flagged', len(flags))
