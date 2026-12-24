# Streams nflverse play-by-play (CC BY 4.0) for one season and writes every touchdown with its kind.
# kinds: rush, rec, int (interception return), fum (defensive fumble return), ret (kickoff/punt/missed-FG return, laterals included),
#        blk (blocked kick recovered for a TD), cov (kick-coverage or muff recovery by the kicking team), ofr (offense recovers its own fumble)
import csv, gzip, io, sys, urllib.request, os, ssl
Y = int(sys.argv[1]); OUT = sys.argv[2]
_ca = [c for c in (os.environ.get('SSL_CERT_FILE'), os.environ.get('REQUESTS_CA_BUNDLE'), os.path.expanduser('~/.ccr/ca-bundle.crt')) if c and os.path.exists(c)]
ctx = ssl.create_default_context(cafile=_ca[0] if _ca else None)   # the system's certificates where no bundle file is set (GitHub's computers)
url = f'https://github.com/nflverse/nflverse-data/releases/download/pbp/play_by_play_{Y}.csv.gz'
rows = []
with urllib.request.urlopen(url, context=ctx) as r:
    for p in csv.DictReader(io.TextIOWrapper(gzip.GzipFile(fileobj=r), encoding='utf-8')):
        if p.get('touchdown') != '1' or p.get('td_player_id') in ('', 'NA', None): continue
        pt = p['play_type']; tdp = p['td_player_id']; tdt = p['td_team']; pos = p['posteam']; de = p['defteam']
        if pt in ('kickoff', 'punt'):
            rets = {p.get('kickoff_returner_player_id'), p.get('punt_returner_player_id')} - {'', 'NA', None}
            recv = de if pt == 'punt' else (pos if p.get('kickoff_attempt') == '1' and False else None)
            if tdp in rets: kind = 'ret'
            elif p.get('punt_blocked') == '1': kind = 'blk'
            else:
                # the receiving team on a kickoff: the returner's team, i.e. not the kicker's team
                kick_team = pos if pt == 'punt' else de
                kind = 'ret' if tdt != kick_team else 'cov'
        elif pt in ('field_goal', 'extra_point'):
            kind = 'ret' if p.get('field_goal_result') == 'missed' and tdt == de else 'blk'
        elif tdt == pos and p.get('pass_touchdown') == '1': kind = 'rec'
        elif tdt == pos and p.get('rush_touchdown') == '1': kind = 'rush'
        elif tdt == pos: kind = 'ofr'
        elif p.get('interception') == '1': kind = 'int'
        else: kind = 'fum'
        rows.append([Y, p['season_type'], p['week'], p['game_id'], tdp, p.get('td_player_name', ''), tdt, pt, kind])
with open(OUT, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo); w.writerow(['season', 'season_type', 'week', 'game_id', 'gsis_id', 'name', 'team', 'play_type', 'kind']); w.writerows(rows)
print(Y, len(rows), flush=True)
