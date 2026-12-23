#!/usr/bin/env bash
# Reruns House Call's independent answer checks. Downloads about 400 MB of free nflverse files (CC BY 4.0) into $HC_HOME,
# rebuilds the question bank three ways and compares the answers. Takes about 15 minutes. Read-only for the game's files.
#   bash verify/run_checks.sh            (results land in $HC_HOME/results, default /tmp/hc-verify/results)
set -euo pipefail
V="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; GAME="$(dirname "$V")"
export HC_HOME="${HC_HOME:-/tmp/hc-verify}"; H="$HC_HOME"; mkdir -p "$H"/{w,src/rw,src/sc,pbpx,results,check}
B=https://github.com/nflverse/nflverse-data/releases/download
get(){ [ -s "$2" ] || curl -sSLf --retry 3 -o "$2" "$B/$1"; }
CUR=$(python3 -I -c "from datetime import datetime;from zoneinfo import ZoneInfo;d=datetime.now(ZoneInfo('America/Detroit'));print(d.year if d.month>=9 else d.year-1)")
# 1. the game's own inputs (same as refresh.sh), into $H/w
C="$GAME/.cache"
for f in players/players.csv draft_picks/draft_picks.csv combine/combine.csv schedules/games.csv; do get "$f" "$H/w/$(basename "$f")"; done
get trades/trades.csv "$H/w/trades_r.csv"; mv -f "$H/w/games.csv" "$H/w/sched.csv" 2>/dev/null || true
cp -n "$C"/reg_*.csv "$C"/post_*.csv "$C"/roster_*.csv "$C"/contracts.csv "$H/w/" 2>/dev/null || true
mkdir -p "$H/w/pbp"; cp -n "$C"/pbp/*.csv "$H/w/pbp/" 2>/dev/null || true
curl -sSLf -o "$H/w/reg_$CUR.csv" "$B/stats_player/stats_player_reg_$CUR.csv" || true
curl -sSLf -o "$H/w/post_$CUR.csv" "$B/stats_player/stats_player_post_$CUR.csv" || rm -f "$H/w/post_$CUR.csv"
curl -sSLf -o "$H/w/roster_$CUR.csv" "$B/rosters/roster_$CUR.csv" || true
python3 -I "$GAME/fetch_weekly.py" "$H/w/weekly_cur.csv" "$CUR" "$CUR" >/dev/null
{ cat "$C/weekly_hist.csv"; tail -n +2 "$H/w/weekly_cur.csv"; } > "$H/w/weekly_all.csv"
python3 -I "$GAME/fetch_pbp.py" "$H/w/pbp/pbp_$CUR.csv" "$CUR" >/dev/null || true
cp "$GAME/schedule.json" "$H/w/schedule.json"
# 2. independent sources: nflverse's older stats release, NFL weekly rosters, PFR snap counts and PFR season stats, full play-by-play
for f in player_stats/player_stats.csv player_stats/player_stats_def.csv player_stats/player_stats_kicking.csv player_stats/player_stats_season.csv \
         player_stats/player_stats_def_season.csv player_stats/player_stats_kicking_season.csv pfr_advstats/advstats_season_def.csv \
         pfr_advstats/advstats_season_pass.csv pfr_advstats/advstats_season_rush.csv pfr_advstats/advstats_season_rec.csv; do get "$f" "$H/src/$(basename "$f")"; done
for y in $(seq 2002 "$CUR"); do get "weekly_rosters/roster_weekly_$y.csv" "$H/src/rw/r$y.csv" || true; done
for y in $(seq 2012 "$CUR"); do get "snap_counts/snap_counts_$y.csv" "$H/src/sc/s$y.csv" || true; done
for y in $(seq 1999 "$CUR"); do [ -s "$H/pbpx/x$y.csv" ] && [ "$y" -lt "$CUR" ] || python3 -I "$V/pbp_extract.py" "$y" "$H/pbpx/x$y.csv"; done
# 3. a copy of the build that also writes which player each answer number is
cp "$GAME/build_data.py" "$H/build_copy.py"; printf "\njson.dump({'pids': pids}, open(os.environ['HC_PIDS'], 'w'))\n" >> "$H/build_copy.py"
build(){ cp "$H/w/schedule.json" "$H/$1/schedule.json"; BREAKAWAY_ALLOW_PATCH=1 HC_PIDS="$H/pids_$1.json" python3 -I "$H/build_copy.py" "$H/$1" "$H/$1/data.json" "$H/$1/schedule.json" > "$H/build_$1.log" 2>&1; }
# game as built, with the fixes in verify/ applied (what the refresh produces once fix_inputs.py runs)
rm -rf "$H/game"; cp -r "$H/w" "$H/game"; python3 -I "$V/fix_inputs.py" "$H/game" "$CUR"; build game
# rebuild on the older nflverse stats release (1999-2024)
rm -rf "$H/legacy"; cp -r "$H/w" "$H/legacy"; python3 -I "$V/legacy_inputs.py" "$H/src" "$H/legacy" $((CUR-2 < 2024 ? CUR-2 : 2024)) "$H/w/reg_2020.csv"
python3 -I - "$H" <<'PY'
import csv,sys
H=sys.argv[1]; r=csv.DictReader(open(f'{H}/w/weekly_all.csv')); leg=list(csv.DictReader(open(f'{H}/legacy/weekly_legacy.csv')))
with open(f'{H}/legacy/weekly_all.csv','w',newline='') as fo:
    w=csv.DictWriter(fo,fieldnames=r.fieldnames); w.writeheader()
    for x in leg: w.writerow({k:x.get(k,'') for k in r.fieldnames})
    for x in r:
        if int(x['season'])>=2025: w.writerow(x)
PY
build legacy
# rebuild with stats recomputed from play-by-play
rm -rf "$H/pbp"; mkdir -p "$H/pbp"; cp -r "$H/w"/* "$H/pbp/"; python3 -I "$V/pbp_inputs.py" "$H/w" "$H/pbp" >/dev/null; build pbp
# 4. compare and check
python3 -I "$V/diff_named.py" "$H/game/data.json" "$H/pbp/data.json" "$H/pids_game.json" "$H/pids_pbp.json" "$H/results/vs_playbyplay.json" > "$H/results/vs_playbyplay.txt"
python3 -I "$V/diff_named.py" "$H/game/data.json" "$H/legacy/data.json" "$H/pids_game.json" "$H/pids_legacy.json" "$H/results/vs_older_release.json" > "$H/results/vs_older_release.txt"
python3 -I "$V/teams.py" && python3 -I "$V/check_teams.py" "$H/game/data.json" "$H/pids_game.json" > "$H/results/teams.txt"
python3 -I "$V/check_colleges.py" "$H/game/data.json" "$H/pids_game.json" > "$H/results/colleges.txt"
cp "$H/check/team_flags.json" "$H/check/college_flags.json" "$H/results/" 2>/dev/null || true
head -2 "$H/results/vs_playbyplay.txt"; cat "$H/results/teams.txt" "$H/results/colleges.txt" | grep -E "checked|flagged"
echo "Results in $H/results. Compare vs_playbyplay.txt with verify/RESULTS.md: every difference listed there is explained."
