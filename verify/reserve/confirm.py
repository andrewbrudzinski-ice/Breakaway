# Lines on stdin: "SEASON<TAB>TEAM<TAB>Name | yes|no | games" from the statscrew roster page check.
# A "yes" with 0 games confirms the Wikipedia reserve listing; it goes into ../reserve_adds.csv. Others go to unconfirmed.tsv.
import sys, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = 'Wikipedia final roster reserve list and statscrew roster with 0 games (checked Dec 24, 2026)'
have = {(r['season'], r['team'], r['name']) for r in csv.DictReader(open(f'{HERE}/../reserve_adds.csv', encoding='utf-8'))}
marks = {}
for l in open(f'{HERE}/wiki_reserve.tsv', encoding='utf-8'):
    p = l.rstrip('\n').split('\t')
    if len(p) >= 4: marks[(p[0], p[1], p[2])] = p[3]
add = open(f'{HERE}/../reserve_adds.csv', 'a', encoding='utf-8', newline=''); w = csv.writer(add)
un = open(f'{HERE}/unconfirmed.tsv', 'a', encoding='utf-8'); n = u = 0
for line in sys.stdin:
    line = line.rstrip('\n')
    if line.count('\t') < 2: continue
    y, t, rest = line.split('\t', 2); parts = [x.strip() for x in rest.split('|')]
    name, ok, games = (parts + ['', ''])[:3]
    if ok.lower() == 'yes' and games in ('0', ''):
        if (y, t, name) not in have: w.writerow([y, t, name, marks.get((y, t, name), 'IR'), 'roster', SRC]); have.add((y, t, name)); n += 1
    else: un.write(f'{y}\t{t}\t{name}\t{ok} {games}\n'); u += 1
print('added', n, 'unconfirmed', u)
