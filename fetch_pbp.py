# Streams nflverse play-by-play for one season and keeps only who-threw-to / sacked / intercepted whom.
# Usage: python3 fetch_pbp.py OUT.csv SEASON
import csv, gzip, io, os, ssl, sys, urllib.request
from collections import Counter
OUT, Y = sys.argv[1], int(sys.argv[2])
ctx = ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE'))
url = f'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{Y}.csv.gz'
c = Counter(); nm = {}
with urllib.request.urlopen(url, context=ctx) as r:
    for row in csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding='utf-8')):
        qb = row.get('passer_player_id') or ''
        if not qb or qb == 'NA': continue
        nm[qb] = row.get('passer_player_name') or nm.get(qb, '')
        def hit(kind, pid, pname):
            if pid and pid != 'NA':
                c[(kind, qb, pid)] += 1; nm[pid] = pname or nm.get(pid, '')
        if row.get('complete_pass') == '1':
            hit('rec', row.get('receiver_player_id'), row.get('receiver_player_name'))
            if row.get('pass_touchdown') == '1':  # a catch-and-lateral touchdown belongs to the man who scored (Petty to Marshall, lateral to Bilal Powell)
                tdp = row.get('td_player_id') or ''
                if tdp in ('', 'NA') or tdp == row.get('receiver_player_id'): hit('td', row.get('receiver_player_id'), row.get('receiver_player_name'))
                else: hit('td', tdp, row.get('td_player_name'))
        if row.get('interception') == '1': hit('int', row.get('interception_player_id'), row.get('interception_player_name'))
        if row.get('sack') == '1':
            hit('sack', row.get('sack_player_id'), row.get('sack_player_name'))
            hit('sack', row.get('half_sack_1_player_id'), row.get('half_sack_1_player_name'))
            hit('sack', row.get('half_sack_2_player_id'), row.get('half_sack_2_player_name'))
with open(OUT, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo); w.writerow(['kind', 'qb', 'qb_name', 'other', 'other_name', 'n', 'season'])
    for (k, qb, o), n in c.items(): w.writerow([k, qb, nm.get(qb, ''), o, nm.get(o, ''), n, Y])
print(Y, len(c), flush=True)
