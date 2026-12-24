# House Call daily data refresh

Runs every day at midnight Eastern, when the puzzle day flips. nflverse posts its nightly stats update around early morning Eastern, so a midnight run picks up the previous night's update (games about a day and a half old).

## Steps for a fresh session

1. Run the refresh script (about 30 seconds once the cache exists):

   ```bash
   bash /mnt/project-files/breakaway/refresh.sh
   ```

   It downloads the changing nflverse files, reuses past seasons from `/mnt/project-files/breakaway/.cache/`, rebuilds `data.json` (the full set, kept for reference), `schedule.json`, and the page files in `site/` (meta.json, names.json, practice.json and one `days/{n}.json` per scheduled day), and checks the result before replacing anything. It stops with an error instead of writing a broken file.

2. Update the House Call page with the new data:
   - Read the page's live version with `mcp__claude-artifacts__get_artifact` for slug `352af455-e12b-4a0f-97fc-d1a5c2b4a667`.
   - Call `mcp__claude-artifacts__publish_files` with that slug, `base_version` set to the live version, and every file in `/mnt/project-files/breakaway/site/` with its path under site/ as `as` (index.html, meta.json, names.json, practice.json, manifest.json, icon.svg, sw.js, days/1.json ... days/N.json). Call list_files first. That's about 70 files, under the 256-per-call limit. The page loads only meta, names (about 170 KB zipped) and today's day file (about 4 KB), never the whole 5,000+ set. Play-by-play for past seasons is cached in .cache/pbp.

3. If step 1 fails, leave the page as it is (yesterday's data still works) and report the error line.

## What stays fixed

- Each day's 12 questions are locked in `schedule.json` two days ahead, so a refresh at or just after midnight can't change the new day's questions. If a locked question ever disappears from the data, only that one is swapped. Later days are re-planned each run so new questions get mixed in.
- The puzzle day flips at midnight Eastern for every player, wherever they are.
- Answer lists for "this season" questions grow as new games come in, which is the point of refreshing.

## How fresh the sources are (checked Dec 22, 2026)

| Source | nflverse update | Notes |
|---|---|---|
| Player stats, season and single games | Nightly | Lags about a day: on Dec 22 the files held games through week 15, while week 16 was played Dec 20 |
| Players (height, weight, college) | Nightly | |
| Schedules, scores, coaches | Several times a day | |
| Contracts (Over The Cap) | Nightly | Needs `pyarrow` to convert; without it the last saved copy is used |
| Draft picks, Pro Bowls, All-Pro | Weekly-ish | |
| Combine | A few times a year | |
| Trades | Last updated May 19, 2026 | In-season trades are missing until nflverse updates it |
| Playoff stats | After playoff games | The 2026 playoff file appears in January |
| Rosters (jersey numbers, 1980s and 1990s teams) | Nightly for the current season | Past seasons come from the cache |

## Re-planning upcoming days

To apply a new daily mix to days nobody has started, run with `BREAKAWAY_REPLAN_FROM=<day number>`. Today and earlier days are never touched.

## Season rollover

The script works out the season from the date: September onward is that year's season, January to August belongs to the previous one. "This season" questions and the draft/trade/contract years follow it automatically.


## Nightly routine without the project folder (fresh clone)

A scheduled run may not have /mnt/project-files. It can run the whole refresh from the repo instead (tested Dec 22, and again from a fresh clone of the private repo on Dec 23: about 4 minutes, same drives as the page).

The repo is now **private** and named **Breakaway** (capital B), so an anonymous clone asks for a login and the tarball download gives 404 (that is why the Dec 23 run failed). The run has to reach it with its own GitHub access:

1. Attach the repo to the run first (`mcp__claude-code-remote__add_repo` with `andrewbrudzinski-ice/Breakaway`), then `git clone --depth 1 https://github.com/andrewbrudzinski-ice/Breakaway.git /tmp/breakaway`. The run's GitHub access signs the clone in. If that tool isn't there, `gh api repos/andrewbrudzinski-ice/Breakaway/tarball/main > /tmp/hc.tgz` and unpack it works with the same access.
2. `cd /tmp/breakaway && bash refresh.sh`. With no project folder it works in the clone, seeds its cache from `data-cache/` (play-by-play, single games through last season, contracts) and downloads the rest.
3. Call `list_files` on the House Call page (slug 352af455-e12b-4a0f-97fc-d1a5c2b4a667), then `publish_files` every file under `/tmp/breakaway/site/` with its path under site/ as `as` (index.html, meta.json, names.json, practice.json, packs/*.json, days/*.json).
4. If the run can push to the repo, commit `schedule.json`, `state.json` and `site/` to main, so the next run starts from tonight's locked days. If it can't, the next run starts from the repo's schedule: today and the next two days stay as published, but later days may be planned again.
