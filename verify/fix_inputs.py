# Corrects the downloaded nflverse stat files before build_data.py reads them. Run from refresh.sh right before the build:
#   python3 -I "$HERE/verify/fix_inputs.py" "$W" "$CUR"
# 1) Defensive touchdowns: nflverse's def_tds counts interception returns only (now and then a fumble return too), so
#    fumble-return scorers were missing from every touchdown question. Each player-game's def_tds becomes the larger of
#    nflverse's number and play-by-play's (interception + fumble returns by the defense; kick plays not counted).
#    Past seasons come from def_tds_pbp.csv; the current season is re-read from nflverse play-by-play each run.
# 2) Three games are missing from nflverse's stats (1999 wk 1 BAL at STL, 2000 wk 3 SD at KC, 2000 wk 6 BUF at MIA).
#    missing_games.csv holds their box-score lines (Pro Football Reference, profootballarchives.com; defense from ESPN's
#    box scores, marked unofficial). They are added to the season totals and the weekly file, once.
# Safe to run twice: defensive TDs use a max, and a missing game is skipped if the weekly file already has it.
import csv, sys, os, glob, collections, subprocess, unicodedata, re
W = sys.argv[1]; CUR = int(sys.argv[2]) if len(sys.argv) > 2 else None
HERE = os.path.dirname(os.path.abspath(__file__))
def f(x):
    try: return float(x)
    except: return 0.0
def norm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[.'`]", '', s); s = re.sub('[^a-z0-9]+', ' ', s).strip()
    return ' '.join(w for w in s.split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv'))
FR = {'STL': 'Rams', 'LA': 'Rams', 'BAL': 'Ravens', 'SD': 'Chargers', 'LAC': 'Chargers', 'KC': 'Chiefs', 'BUF': 'Bills', 'MIA': 'Dolphins'}
# --- defensive TDs by play-by-play ---
rows = [r for r in csv.DictReader(open(f'{HERE}/def_tds_pbp.csv')) if CUR is None or int(r['season']) != CUR]
if CUR:
    tmp = f'{W}/pbp_events_{CUR}.csv'
    try:
        subprocess.run([sys.executable, '-I', f'{HERE}/pbp_extract.py', str(CUR), tmp], check=True, capture_output=True, timeout=600)
        for r in csv.DictReader(open(tmp)):
            if f(r['dtd']) > 0:
                rows.append(dict(season=r['season'], season_type=r['season_type'], week=r['week'], game_id=r['game_id'], gsis_id=r['pid'],
                                 pbp_name=r['name'], team=r['team'], int_return_tds=f(r['dtd_int']), fumble_return_tds=f(r['dtd_fum'])))
    except Exception as e:
        print('fix_inputs: could not read this season\'s play-by-play, keeping saved defensive TDs only:', e)
        rows += [r for r in csv.DictReader(open(f'{HERE}/def_tds_pbp.csv')) if int(r['season']) == CUR]
DT = collections.Counter(); DTW = collections.Counter()
for r in rows:
    n = f(r['int_return_tds']) + f(r['fumble_return_tds']); st = 'reg' if r['season_type'] == 'REG' else 'post'
    DT[(st, int(r['season']), r['gsis_id'])] += n; DTW[(int(r['season']), int(float(r['week'])), r['season_type'], r['gsis_id'])] += n
# --- missing games ---
MG = list(csv.DictReader(open(f'{HERE}/missing_games.csv')))
STATC = ['attempts','completions','passing_yards','passing_tds','passing_interceptions','carries','rushing_yards','rushing_tds','receptions','receiving_yards','receiving_tds','def_sacks','def_interceptions','def_tds','fg_made']
rd = csv.DictReader(open(f'{W}/weekly_all.csv', encoding='utf-8')); wfields = rd.fieldnames; wrows = list(rd)
have = {(r['season'], str(int(float(r['week']))), FR.get(r['recent_team'] or r['team'], r['recent_team'] or r['team'])) for r in wrows if r['season_type'] == 'REG'}
idx = {}
for y in (1999, 2000):
    if os.path.exists(f'{W}/reg_{y}.csv'):
        for r in csv.DictReader(open(f'{W}/reg_{y}.csv', encoding='utf-8')):
            idx[(y, norm(r['player_display_name']), FR.get(r['recent_team'], r['recent_team']))] = r['player_id']
byname = collections.defaultdict(list)
if os.path.exists(f'{W}/players.csv'):
    for r in csv.DictReader(open(f'{W}/players.csv', encoding='utf-8')):
        byname[norm(r['display_name'])].append((r['gsis_id'], r.get('rookie_season') or ''))
add = collections.defaultdict(collections.Counter); mgw = []; skipped = set()
for r in MG:
    y = int(r['season'])
    if (r['season'], r['week'], FR.get(r['team'], r['team'])) in have: skipped.add(r['game_id']); continue
    pid = idx.get((y, norm(r['name']), FR.get(r['team'], r['team'])))
    if not pid:   # traded during the season, so his season row is under the other team: match by name if only one player fits
        c = [g for g, rk in byname.get(norm(r['name']), []) if rk and int(float(rk)) <= y]
        pid = c[0] if len(c) == 1 else None
    if not pid: continue
    r['pid'] = pid
    for c in STATC: add[(y, pid)][c] += f(r[c])
    add[(y, pid)]['fg_long'] = max(add[(y, pid)]['fg_long'], f(r['fg_long'])); mgw.append(r)
# --- write season files ---
for fn in glob.glob(f'{W}/reg_*.csv') + glob.glob(f'{W}/post_*.csv'):
    b = os.path.basename(fn); st, y = b[:-4].split('_'); y = int(y)
    rd = csv.DictReader(open(fn, encoding='utf-8')); fields = rd.fieldnames; rs = list(rd)
    for r in rs:
        k = (st, y, r['player_id'])
        if k in DT and 'def_tds' in r: r['def_tds'] = max(f(r['def_tds']), DT[k])
        if st == 'reg' and (y, r['player_id']) in add:
            a = add[(y, r['player_id'])]
            for c in STATC:
                if c in r: r[c] = f(r[c]) + a[c]
            r['games'] = f(r['games']) + 1
            if a['fg_long'] > f(r.get('fg_long')): r['fg_long'] = a['fg_long']
            if a['fg_long'] >= 50 and 'fg_made_50_59' in r: r['fg_made_50_59'] = f(r['fg_made_50_59']) + 1
    with open(fn, 'w', newline='', encoding='utf-8') as fo:
        w = csv.DictWriter(fo, fieldnames=fields); w.writeheader(); w.writerows(rs)
for r in wrows:
    k = (int(r['season']), int(float(r['week'])), r['season_type'], r['player_id'])
    if k in DTW: r['def_tds'] = max(f(r['def_tds']), DTW[k])
for r in mgw:
    row = {c: '' for c in wfields}; tm = r['team']
    row.update(player_id=r['pid'], player_display_name=r['name'], season=r['season'], week=r['week'], season_type='REG', recent_team=tm, team=tm, opponent_team=r['opponent'])
    for c in wfields:
        if c in STATC: row[c] = r[c]
    wrows.append(row)
with open(f'{W}/weekly_all.csv', 'w', newline='', encoding='utf-8') as fo:
    w = csv.DictWriter(fo, fieldnames=wfields); w.writeheader(); w.writerows(wrows)
print(f'fix_inputs: defensive TD scorer-games {len(DTW)}, missing-game lines added {len(mgw)}, games already present {sorted(skipped)}')
