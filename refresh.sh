#!/usr/bin/env bash
# House Call daily refresh: re-pulls nflverse data, rebuilds data.json, and writes the page files to site/ (one small file per day).
# Run:  bash refresh.sh   (from the project folder, or from a fresh clone of the repo)
# Then republish the files in site/ to the House Call page (see REFRESH.md). Nothing here deploys anywhere.
set -euo pipefail
# where the game lives: BREAKAWAY_HOME if set, else the project folder if this session has it, else the folder this script is in (a repo clone)
if [ -n "${BREAKAWAY_HOME:-}" ]; then HERE="$BREAKAWAY_HOME"
elif [ -f /mnt/project-files/breakaway/build_data.py ]; then HERE=/mnt/project-files/breakaway
else HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; fi
echo "Working in $HERE"
CACHE="$HERE/.cache"   # past seasons never change, so they are kept between runs
mkdir -p "$CACHE/pbp"
# a fresh clone has no cache: seed the slow parts (single games, play-by-play, contracts) from data-cache/ in the repo
if [ -d "$HERE/data-cache" ]; then
  [ -s "$CACHE/weekly_hist.csv" ] || { gunzip -c "$HERE/data-cache/weekly_hist.csv.gz" > "$CACHE/weekly_hist.csv"; cp "$HERE/data-cache/weekly_hist.through" "$CACHE/"; }
  [ -s "$CACHE/contracts.csv" ] || cp "$HERE/data-cache/contracts.csv" "$CACHE/contracts.csv"
  for f in "$HERE"/data-cache/pbp/*.csv; do [ -s "$CACHE/pbp/$(basename "$f")" ] || cp "$f" "$CACHE/pbp/"; done
  # past seasons' stats and rosters never change: a clone gets them from the repo instead of 100 downloads that could fail
  for f in "$HERE"/data-cache/seasons/*.csv.gz; do [ -e "$f" ] || continue; b=$(basename "$f" .gz); [ -s "$CACHE/$b" ] || gunzip -c "$f" > "$CACHE/$b"; done
fi
rm -rf /tmp/breakaway-refresh
mkdir -p /tmp/breakaway-refresh "$CACHE"
W=/tmp/breakaway-refresh
B=https://github.com/nflverse/nflverse-data/releases/download
get(){ curl -sSLf --retry 3 --retry-delay 5 -o "$2" "$B/$1"; }
get schedules/games.csv "$W/sched.csv"
# the season turns over at its first regular-season game, not on Sept 1 (no stats exist before kickoff)
CUR=$(python3 -I - "$W/sched.csv" <<'PY'
import csv, sys
from datetime import datetime
from zoneinfo import ZoneInfo
d = datetime.now(ZoneInfo('America/Detroit')).date()
y = d.year if d.month >= 9 else d.year - 1
try:
    first = min(r['gameday'] for r in csv.DictReader(open(sys.argv[1])) if r['season'] == str(y) and r['game_type'] == 'REG')
    if d.isoformat() < first: y -= 1
except Exception: pass
print(y)
PY
)
export BREAKAWAY_SEASON=$CUR
echo "Season $CUR"

# files that change during the year
get players/players.csv "$W/players.csv"
get draft_picks/draft_picks.csv "$W/draft_picks.csv"
get combine/combine.csv "$W/combine.csv"
get trades/trades.csv "$W/trades_r.csv"

# season stats: past seasons from the cache, the current season fresh
for y in $(seq 1999 "$CUR"); do
  for kind in reg post; do
    f="${kind}_${y}.csv"
    if [ "$y" -lt "$CUR" ] && [ -s "$CACHE/$f" ]; then cp "$CACHE/$f" "$W/$f"; continue; fi
    if get "stats_player/stats_player_${kind}_${y}.csv" "$W/$f"; then
      if [ "$y" -lt "$CUR" ]; then cp "$W/$f" "$CACHE/$f"; fi
    else
      # in season (Sept to Feb) this season's regular-season file must come down, or every "this season" question would vanish and locked days would change
      MO=$(TZ=America/Detroit date +%-m)
      if [ "$y" -eq "$CUR" ] && [ "$kind" = reg ] && { [ "$MO" -ge 9 ] || [ "$MO" -le 2 ]; }; then
        echo "STOP: this season's stats ($f) didn't download. Keeping yesterday's site."; exit 1
      fi
      if [ "$y" -lt "$CUR" ]; then echo "STOP: a past season's file ($f) didn't download and isn't cached. Keeping yesterday's site."; exit 1; fi
      echo "no $f yet"; rm -f "$W/$f"
    fi
  done
done

# rosters (jersey numbers, 1980s and 1990s teams): past seasons from the cache
for y in $(seq 1980 "$CUR"); do
  f="roster_${y}.csv"
  if [ "$y" -lt "$CUR" ] && [ -s "$CACHE/$f" ]; then cp "$CACHE/$f" "$W/$f"; continue; fi
  if get "rosters/roster_${y}.csv" "$W/$f"; then
    if [ "$y" -lt "$CUR" ]; then cp "$W/$f" "$CACHE/$f"; fi
  else
    if [ "$y" -lt "$CUR" ]; then echo "STOP: a past season's roster ($f) didn't download and isn't cached. Keeping yesterday's site."; exit 1; fi
    echo "no $f"; rm -f "$W/$f"
  fi
done

# single-game stats: history once, then only the current season
if [ ! -s "$CACHE/weekly_hist.csv" ] || [ "$(cat "$CACHE/weekly_hist.through" 2>/dev/null)" != "$((CUR-1))" ]; then
  python3 -I "$HERE/fetch_weekly.py" "$CACHE/weekly_hist.csv" 1999 $((CUR-1))
  echo $((CUR-1)) > "$CACHE/weekly_hist.through"
fi
python3 -I "$HERE/fetch_weekly.py" "$W/weekly_cur.csv" "$CUR" "$CUR"
{ cat "$CACHE/weekly_hist.csv"; tail -n +2 "$W/weekly_cur.csv"; } > "$W/weekly_all.csv"

# contracts: nflverse only ships them as parquet; convert when pyarrow is available, otherwise keep the last CSV
if python3 -I -c "import pyarrow" 2>/dev/null && get contracts/historical_contracts.parquet "$W/contracts.parquet"; then
  python3 -I -c "
import csv,sys,pyarrow.parquet as pq
rows=pq.read_table(sys.argv[1],columns=['player','position','team','year_signed','value','apy','gsis_id']).to_pylist()
w=csv.DictWriter(open(sys.argv[2],'w',newline='',encoding='utf-8'),fieldnames=['player','position','team','year_signed','value','apy','gsis_id']);w.writeheader();w.writerows(rows)
print('contracts',len(rows))" "$W/contracts.parquet" "$CACHE/contracts.csv"
else
  echo "pyarrow not available: using the contracts saved on $(date -r "$CACHE/contracts.csv" +%F 2>/dev/null || echo never)"
fi
[ -s "$CACHE/contracts.csv" ] && cp "$CACHE/contracts.csv" "$W/contracts.csv"

# build, check, then swap in
# play-by-play connections (who caught, intercepted or sacked whom): past seasons cached
mkdir -p "$W/pbp" "$CACHE/pbp"
for y in $(seq 1999 "$CUR"); do
  f="pbp_${y}.csv"
  if [ "$y" -lt "$CUR" ] && [ -s "$CACHE/pbp/$f" ]; then cp "$CACHE/pbp/$f" "$W/pbp/$f"; continue; fi
  if python3 -I "$HERE/fetch_pbp.py" "$W/pbp/$f" "$y"; then
    if [ "$y" -lt "$CUR" ]; then cp "$W/pbp/$f" "$CACHE/pbp/$f"; fi
  else
    MO=$(TZ=America/Detroit date +%-m)
    if [ "$y" -eq "$CUR" ] && { [ "$MO" -ge 9 ] || [ "$MO" -le 2 ]; }; then echo "STOP: this season's play-by-play didn't download. Keeping yesterday's site."; exit 1; fi
    echo "no play-by-play for $y"; rm -f "$W/pbp/$f"
  fi
done

# correct known gaps in the nflverse files first (fumble-return TDs, three 1999-2000 games); see verify/RESULTS.md
python3 -I "$HERE/verify/fix_inputs.py" "$W" "$CUR"
# who was with which team this season: weekly game rosters and snap counts (past seasons are in verify/team_seasons.csv)
mkdir -p "$W/ts"
if get "weekly_rosters/roster_weekly_${CUR}.csv" "$W/ts/roster_weekly_${CUR}.csv" && { get "snap_counts/snap_counts_${CUR}.csv" "$W/ts/snap_counts_${CUR}.csv" || true; }; then
  python3 -I "$HERE/verify/team_seasons.py" "$W/team_seasons_cur.csv" "$W/ts" "$CUR" "$CUR"
else
  MO=$(TZ=America/Detroit date +%-m)
  if [ "$MO" -ge 9 ] || [ "$MO" -le 2 ]; then echo "STOP: this season's weekly rosters didn't download. Keeping yesterday's site."; exit 1; fi
fi
# this season's touchdowns by kind (returns, blocked kicks, kick-coverage recoveries); past seasons are in verify/td_kinds.csv
python3 -I "$HERE/verify/tds_pbp.py" "$CUR" "$W/td_kinds_cur.csv" || {
  MO=$(TZ=America/Detroit date +%-m)
  if [ "$MO" -ge 9 ] || [ "$MO" -le 2 ]; then echo "STOP: this season's touchdown kinds didn't download, so return and defensive TD answers would change. Keeping yesterday's site."; exit 1; fi
  echo "no touchdown kinds for $CUR, using the season file's special-teams TDs"; rm -f "$W/td_kinds_cur.csv"; }
cp "$HERE/schedule.json" "$W/schedule.json" 2>/dev/null || true
cp "$HERE/state.json" "$W/state.json" 2>/dev/null || true   # ids already shown in practice, and every renamed question id
# the repo is the public copy: when this run works from the project folder, take tomorrow's and the next day's drives from the
# repo's schedule if its nightly job planned them differently, so the House Call page and a site hosted from the repo never disagree
if [ "$HERE" = /mnt/project-files/breakaway ] && [ -s "$W/schedule.json" ]; then
  if curl -fsSL --max-time 30 "https://raw.githubusercontent.com/andrewbrudzinski-ice/Breakaway/main/schedule.json" -o "$W/schedule_repo.json" 2>/dev/null; then
    python3 -I - "$W/schedule.json" "$W/schedule_repo.json" <<'PY' || echo "repo schedule not used"
import json, sys
from datetime import datetime, date
from zoneinfo import ZoneInfo
n = (datetime.now(ZoneInfo('America/Detroit')).date() - date(2026, 12, 21)).days + 1
mine, repo = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
took = [k for k, v in repo.items() if n < int(k) <= n + 2 and mine.get(k) != v]
for k in took: mine[k] = repo[k]
if took: json.dump(mine, open(sys.argv[1], 'w'), separators=(',', ':')); print('took days', took, "from the repo's schedule")
PY
  fi
fi
if [ ! -s "$W/state.json" ] && [ -z "${BREAKAWAY_FIRST_BUILD:-}" ]; then echo "STOP: state.json is missing, so practice questions could slip into daily drives. Keeping yesterday's site."; exit 1; fi
if [ ! -s "$W/schedule.json" ] && [ -z "${BREAKAWAY_FIRST_BUILD:-}" ]; then echo "STOP: schedule.json is missing, so locked days would be planned again. Keeping yesterday's site."; exit 1; fi
rm -rf /tmp/breakaway-site
mkdir -p /tmp/breakaway-site
export BREAKAWAY_SITE=/tmp/breakaway-site
python3 -I "$HERE/build_data.py" "$W" "$W/data.json" "$W/schedule.json" | grep -E "^(players|era balance|contracts|site files|STOP|typed answer|other-name|FIXQ|fix_inputs|traded|whole-season reserve|reserve add|missing names|spelling)" | cut -c1-200
python3 -I - "$W/data.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert len(d['qs'])>=4000 and len(d['names'])>=20000, 'build looks too small'
print('checked:', len(d['qs']), 'questions,', len(d['names']), 'names, built', d['built'], ', days scheduled', len(d['sched']))
PY
cp "$W/data.json" "$HERE/data.json"
cp "$W/schedule.json" "$HERE/schedule.json"
cp "$W/state.json" "$HERE/state.json" 2>/dev/null || true

# the page's files: today's questions, names, a practice pack, plus the page itself
mkdir -p "$HERE/site/days"
cp /tmp/breakaway-site/names.json /tmp/breakaway-site/meta.json /tmp/breakaway-site/practice.json "$HERE/site/"
rm -rf "$HERE/site/days"; mkdir -p "$HERE/site/days"; cp /tmp/breakaway-site/days/*.json "$HERE/site/days/"   # later days are not published
rm -rf "$HERE/site/packs"; mkdir -p "$HERE/site/packs"; cp /tmp/breakaway-site/packs/*.json "$HERE/site/packs/"
cp "$HERE/index.html" "$HERE/manifest.json" "$HERE/icon.svg" "$HERE/sw.js" "$HERE/site/"
for f in icon-180.png icon-192.png icon-512.png og.png; do [ -f "$HERE/$f" ] && cp "$HERE/$f" "$HERE/site/"; done
# once the game has a public address, put it in site_url.txt (one line, like https://example.com): shared results then end with
# the link, and chats show the preview picture. With no file, the page keeps no link and no preview tags.
if [ -s "$HERE/site_url.txt" ]; then
  python3 -I - "$HERE/site/index.html" "$(head -1 "$HERE/site_url.txt")" <<'PY'
import sys, re
p, url = sys.argv[1], sys.argv[2].strip().rstrip('/')
assert re.fullmatch(r'https://[A-Za-z0-9.-]+(/[A-Za-z0-9._~/-]*)?', url), 'site_url.txt must hold one https address'
s = open(p, encoding='utf-8').read()
s = re.sub(r'<!--HOSTED (.*?) HOSTED-->', lambda m: m.group(1).replace('%SITE_URL%', url), s, flags=re.S)
s = s.replace("const SITE_URL='';", "const SITE_URL=" + repr(url) + ";")
open(p, 'w', encoding='utf-8').write(s); print('site address set:', url)
PY
fi
echo "site: $(ls "$HERE/site/days" | wc -l) day files"
echo "Done. Now republish the files in $HERE/site to the House Call page (see REFRESH.md)."
