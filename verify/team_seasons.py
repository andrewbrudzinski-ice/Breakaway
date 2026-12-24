# Who was with which team each season, from nflverse weekly rosters (2002 on) and snap counts (2013 on), CC BY 4.0.
# Writes gsis_id, season, team, played (1 = played a game for them), reserve (1 = on their injured reserve / PUP / NFI list), numbers (worn in game weeks).
# Usage: python3 team_seasons.py OUT.csv DIR Y0 Y1     (DIR holds roster_weekly_YYYY.csv and snap_counts_YYYY.csv)
import csv, sys, os, collections
OUT, D, Y0, Y1 = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
IR = {'R01', 'R48', 'R40', 'W03', 'R04', 'R05', 'R27'}       # injured reserve, designated to return, PUP, NFI
played = set(); reserve = set(); nums = collections.defaultdict(set); snapped = set(); posc = collections.defaultdict(collections.Counter)
pfr2g = {}
for y in range(Y0, Y1 + 1):
    fp = os.path.join(D, f'roster_weekly_{y}.csv')
    if not os.path.exists(fp): print('no weekly roster for', y); continue
    rows = [r for r in csv.DictReader(open(fp, encoding='utf-8')) if r['gsis_id'] and r['game_type'] == 'REG']
    weeks = collections.defaultdict(set)
    for r in rows:
        weeks[(r['gsis_id'], r['team'])].add(r['week'])
        if r.get('pfr_id'): pfr2g[r['pfr_id']] = r['gsis_id']
    for r in rows:
        k = (r['gsis_id'], y, r['team']); st = r['status']; code = r.get('status_description_abbr') or ''
        if y == 2016 and weeks[(r['gsis_id'], r['team'])] <= {'1', '2'}: continue   # 2016 week-1/2-only rows are camp players before cutdown (Vick, Colston)
        if r.get('position'): posc[k][r['position']] += 1
        if (st in ('RES', 'PUP') and (code in IR or (code == '' and y < 2020))) : reserve.add(k)
        if y >= 2017:
            if st == 'ACT': played.add(k)
        elif st != 'DEV': played.add(k)   # 2002-2016: the weekly files repeat the season-end status, but a row means he was with them in season
        if st in ('ACT', 'INA') and (r.get('jersey_number') or '').replace('.0', '').isdigit(): nums[k].add(int(float(r['jersey_number'])))
    sp = os.path.join(D, f'snap_counts_{y}.csv')
    if y >= 2013 and os.path.exists(sp):
        for r in csv.DictReader(open(sp, encoding='utf-8')):
            g = pfr2g.get(r['pfr_player_id'])
            snaps = sum(float(r[c] or 0) for c in ('offense_snaps', 'defense_snaps', 'st_snaps'))
            if not g or snaps <= 0: continue
            t = r['team']
            if r['game_type'] == 'SB' and (g, y, t) not in played and (g, y, r.get('opponent', '')) in played: t = r['opponent']  # XLIX, 50 and LIII rows carry the other team
            played.add((g, y, t)); snapped.add((g, y, t))   # playoff snaps count too (Bridgewater, Elijah Moore)
with open(OUT, 'w', newline='', encoding='utf-8') as fo:
    w = csv.writer(fo); w.writerow(['gsis_id', 'season', 'team', 'played', 'reserve', 'numbers', 'snaps', 'pos'])
    for k in sorted(played | reserve | set(nums)):
        w.writerow([k[0], k[1], k[2], int(k in played), int(k in reserve and k not in played), ' '.join(str(n) for n in sorted(nums.get(k, ()))),
                    int(k in snapped), (posc[k].most_common(1)[0][0] if posc.get(k) else '')])
print('team seasons:', len(played | reserve), 'played', len(played), 'reserve only', len(reserve - played))
