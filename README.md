# House Call

A daily football trivia drive. You start at your own 25 with four downs to gain 10. Each play is an open question ("Name a player on the 1984 49ers"), and the rarer your answer, the more yards you gain: Common 5, Solid 7, Deep cut 10, Rare 20, Breakaway 35 (the top tier keeps the name Breakaway). The play clock is 25 seconds, and running out means a 5-yard sack. On 4th down you go for it or try a field goal. If a drive ends with plays left, a new one starts from your own 25, and points add up over all 12 plays. Everyone gets the same drive each day, and it changes at midnight Eastern.

Single-file, mobile-first vanilla HTML/CSS/JS with localStorage and a service worker. No build step for the page.

## What's here

- `site/`: the playable page and its data. Open `site/index.html` from any static host (it fetches JSON, so a plain `file://` open won't load data). It loads `meta.json`, `names.json` and only today's `days/{n}.json`, plus `practice.json` and `packs/*.json` (themed practice packs) when you practice. Past drives replay from `days/`.
- `index.html`, `manifest.json`, `icon.svg`, `sw.js`: the page source. `refresh.sh` copies them into `site/`.
- `build_data.py`: builds about 5,000 questions from nflverse data and plans the daily schedule.
- `fetch_weekly.py`, `fetch_pbp.py`: condense weekly stats and play-by-play into the small files the build reads.
- `refresh.sh`: downloads fresh data, rebuilds, checks the result and writes `site/`. Run it from a clone with `BREAKAWAY_HOME=$(pwd) bash refresh.sh`. Needs Python 3 and curl; pyarrow is optional (for contracts).
- `schedule.json`: the locked daily schedule. Past days, today and the next two days never change on a rebuild. Keep this file.
- `REFRESH.md`: the daily refresh steps. `LEADERBOARD.md`: how to turn on the optional daily leaderboard (Supabase).

Not in the repo (rebuilt by `refresh.sh`): `.cache/` (downloaded nflverse files, about 90 MB) and `data.json` (the full question set in one file, about 3 MB).

## Data credits

Player, game, roster, draft, combine, trade and play-by-play data from [nflverse](https://github.com/nflverse/nflverse-data) (CC BY 4.0). Contract data from Over The Cap via nflverse. Not affiliated with any league or team.
