# Whole-season injured reserve check, step by step (Dec 24). Input lines on stdin:
#   "SEASON<TAB>TEAM<TAB>Name | marker" from a Wikipedia final-roster reserve list.
# Prints the players the bank's "Name a player on the SEASON TEAM" question doesn't already take, and keeps every line in wiki_reserve.tsv.
import json, re, sys, unicodedata, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
def nm(s):
    s = unicodedata.normalize('NFD', s); s = ''.join(c for c in s if not unicodedata.combining(c)).lower()
    s = re.sub(r"[.'’ʻ`]", '', s); s = re.sub(r'\b(jr|sr|ii|iii|iv)\b', '', s); w = s.split()
    out = []
    for x in w:
        if len(x) == 1 and out and len(out[-1]) <= 2 and out[-1].isalpha() and len(out[-1]) < 3 and not out[-1] in ('de',): out[-1] += x
        else: out.append(x)
    return ' '.join(out)   # J. J. Johnson = JJ Johnson
d = json.load(open(f'{HERE}/../../data.json')); N = d['names']
tsn = {}
for q in d['qs']:
    m = re.match(r'Name a player on the (\d{4}) (.+?)( team)?$', q['t'])
    if q['k'] == 'tsn' and m: tsn[(m.group(1), m.group(2))] = {nm(N[i]) for i in q['a']}
added = {(r['season'], r['team'], nm(r['name'])) for r in csv.DictReader(open(f'{HERE}/../reserve_adds.csv', encoding='utf-8'))}
seen = set()
if os.path.exists(f'{HERE}/wiki_reserve.tsv'):
    seen = {tuple(l.rstrip('\n').split('\t')[:3]) for l in open(f'{HERE}/wiki_reserve.tsv', encoding='utf-8')}
out = open(f'{HERE}/wiki_reserve.tsv', 'a', encoding='utf-8'); miss = {}
for line in sys.stdin:
    line = line.rstrip('\n')
    if not line.strip() or line.count('\t') < 2: continue
    y, t, rest = line.split('\t', 2)
    name, _, mark = rest.partition('|'); name = name.strip(); mark = mark.strip().strip('()') or 'IR'
    if name.upper() == 'NONE' or mark.lower().startswith(('susp', 'exempt', 'left squad')): continue   # suspended players are left out on purpose
    if (y, t, name) not in seen: out.write(f'{y}\t{t}\t{name}\t{mark}\n'); seen.add((y, t, name))
    a = tsn.get((y, t))
    if a is None: print('no question for', y, t); continue
    if nm(name) in a or (y, t, nm(name)) in added: continue
    miss.setdefault((y, t), []).append(name)
for (y, t), v in miss.items(): print(f'{y}\t{t}\t' + ', '.join(v))
