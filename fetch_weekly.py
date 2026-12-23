# Streams nflverse weekly player stats and keeps only the columns House Call needs.
import csv, io, sys, urllib.request, os, ssl
OUT = sys.argv[1]
Y0 = int(sys.argv[2]) if len(sys.argv) > 2 else 1999
Y1 = int(sys.argv[3]) if len(sys.argv) > 3 else 2026
KEEP = ['player_id','player_display_name','position','position_group','season','week','season_type','recent_team','team','opponent_team',
        'attempts','completions','passing_interceptions','carries',
        'passing_yards','passing_tds','rushing_yards','rushing_tds','receptions','receiving_yards','receiving_tds',
        'def_sacks','def_interceptions','fg_made','special_teams_tds','def_tds']
ctx = ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE') or os.environ.get('REQUESTS_CA_BUNDLE'))
w = None
bad = False
with open(OUT, 'w', newline='', encoding='utf-8') as fo:
    for y in range(Y0, Y1 + 1):
        url = f'https://github.com/nflverse/nflverse-data/releases/download/stats_player/stats_player_week_{y}.csv'
        try:
            with urllib.request.urlopen(url, context=ctx) as r:
                rd = csv.DictReader(io.TextIOWrapper(r, encoding='utf-8'))
                if w is None:
                    w = csv.DictWriter(fo, fieldnames=KEEP); w.writeheader()
                n = 0
                for row in rd:
                    w.writerow({k: row.get(k, '') for k in KEEP}); n += 1
            print(y, n, flush=True)
        except Exception as e:
            print(y, 'ERR', e, flush=True); bad = True

if bad: sys.exit(1)  # a missing year would silently drop every game of it
