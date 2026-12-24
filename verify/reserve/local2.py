# Second source for a Wikipedia reserve listing, from data that doesn't come from Wikipedia:
#  - nflverse rosters: on the same team the season before or after, or
#  - nflverse draft file: drafted by that team within the 3 seasons before (or that season), or
#  - Over The Cap contracts (via nflverse): a contract with that team signed in the 4 seasons before (or that season),
# and no nflverse stats or roster row with another team that season. Input lines "SEASON<TAB>TEAM<TAB>Name, Name, ...".
# Prints CONFIRMED / UNCONFIRMED lines; --write appends confirmed ones to ../reserve_adds.csv and the rest to unconfirmed.tsv.
import csv, sys, os, re, glob, unicodedata, collections
HERE = os.path.dirname(os.path.abspath(__file__)); DL = os.environ.get('HC_DL', '/tmp/breakaway-refresh')
sys.path.insert(0, f'{HERE}/..')
def nm(s):
    s = unicodedata.normalize('NFD', s); s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[.'’ʻ`]", '', s); s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s); out = []
    for x in s.split():
        if len(x) == 1 and out and len(out[-1]) <= 2: out[-1] += x
        else: out.append(x)
    return ' '.join(out)
AB = {'ARI':'Cardinals','ATL':'Falcons','BAL':'Ravens','BUF':'Bills','CAR':'Panthers','CHI':'Bears','CIN':'Bengals','CLE':'Browns','DAL':'Cowboys','DEN':'Broncos','DET':'Lions','GB':'Packers','HOU':'Texans','IND':'Colts','JAX':'Jaguars','JAC':'Jaguars','KC':'Chiefs','MIA':'Dolphins','MIN':'Vikings','NE':'Patriots','NO':'Saints','NYG':'Giants','NYJ':'Jets','OAK':'Raiders','LV':'Raiders','PHI':'Eagles','PIT':'Steelers','SD':'Chargers','LAC':'Chargers','SF':'49ers','SEA':'Seahawks','STL':'Rams','LA':'Rams','LAR':'Rams','TB':'Buccaneers','TEN':'Titans','WAS':'Washington','HST':'Texans'}
AB.update({'NWE':'Patriots','GNB':'Packers','TAM':'Buccaneers','SFO':'49ers','KAN':'Chiefs','NOR':'Saints','SDG':'Chargers','RAM':'Rams','RAI':'Raiders','LVR':'Raiders','PHO':'Cardinals'})   # draft file (Pro Football Reference) codes
OTC = {'Cardinals':'Cardinals','Redskins':'Washington','Commanders':'Washington','Football Team':'Washington'}
rost = collections.defaultdict(set)   # (nm, season) -> teams
for f in glob.glob(f'{DL}/roster_*.csv'):
    for r in csv.DictReader(open(f, encoding='utf-8')):
        t = AB.get(r['team']); 
        if t and r['season'].isdigit(): rost[(nm(r['full_name']), int(r['season']))].add(t)
for y in range(1999, 2027):
    for k in ('reg', 'post'):
        f = f'{DL}/{k}_{y}.csv'
        if not os.path.exists(f): continue
        for r in csv.DictReader(open(f, encoding='utf-8')):
            t = AB.get(r.get('recent_team') or r.get('team') or '')
            n_ = r.get('player_display_name') or r.get('player_name') or ''
            if t: rost[(nm(n_), y)].add(t)
draft = collections.defaultdict(list)
for r in csv.DictReader(open(f'{DL}/draft_picks.csv', encoding='utf-8')):
    t = AB.get(r['team'])
    if t: draft[nm(r['pfr_player_name'])].append((int(r['season']), t))
con = collections.defaultdict(list)
for r in csv.DictReader(open(f'{DL}/contracts.csv', encoding='utf-8')):
    for t in re.split(r'[/,]', r['team']):
        t = OTC.get(t.strip(), t.strip())
        if r['year_signed'].isdigit(): con[nm(r['player'])].append((int(r['year_signed']), t))
def check(y, t, name):
    k = nm(name)
    other = rost.get((k, y), set()) - {t}
    if other: return None, f'with {"/".join(sorted(other))} that season'
    if t in rost.get((k, y - 1), set()) or t in rost.get((k, y + 1), set()): return 'nflverse roster the season before or after', ''
    if any(t == tt and y - 3 <= dy <= y for dy, tt in draft.get(k, [])): return 'drafted by the team (nflverse draft file)', ''
    c = sorted(con.get(k, []))
    last = [tt for sy, tt in c if sy <= y and sy >= y - 4]
    if last and last[-1] == t: return 'contract with the team (Over The Cap)', ''
    return None, 'no second source'
SRC = 'Wikipedia final roster reserve list; second source: {} (checked Dec 24, 2026)'
write = '--write' in sys.argv
have = {(r['season'], r['team'], r['name']) for r in csv.DictReader(open(f'{HERE}/../reserve_adds.csv', encoding='utf-8'))}
marks = {tuple(l.rstrip('\n').split('\t')[:3]): l.rstrip('\n').split('\t')[3] for l in open(f'{HERE}/wiki_reserve.tsv', encoding='utf-8') if l.count('\t') >= 3}
if write: add = csv.writer(open(f'{HERE}/../reserve_adds.csv', 'a', encoding='utf-8', newline='')); un = open(f'{HERE}/unconfirmed.tsv', 'a', encoding='utf-8')
nc = nu = 0
for line in sys.stdin:
    line = line.rstrip('\n')
    if line.count('\t') < 2: continue
    y, t, names = line.split('\t', 2); y_ = int(y)
    for name in [x.strip() for x in names.split(',') if x.strip()]:
        src, why = check(y_, t, name)
        if src:
            nc += 1; print('CONFIRMED  ', y, t, name, '|', src)
            if write and (y, t, name) not in have: add.writerow([y, t, name, marks.get((y, t, name), 'IR').strip('.') or 'IR', 'roster', SRC.format(src)]); have.add((y, t, name))
        else:
            nu += 1; print('UNCONFIRMED', y, t, name, '|', why)
            if write: un.write(f'{y}\t{t}\t{name}\t{why}\n')
print('confirmed', nc, 'unconfirmed', nu)
