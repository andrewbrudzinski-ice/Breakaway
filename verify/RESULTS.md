# House Call answer check (Dec 23, 2026)

Every question's accepted answers were compared with free sources that are independent of the files `build_data.py` reads.
Rerun with `bash verify/run_checks.sh` (about 5 minutes once downloads are cached, about 400 MB the first time).

## Sources added (all free)

| Source | Covers | Terms |
|---|---|---|
| nflverse `player_stats` (older nflfastR stat pipeline) | season and game stats 1999-2024 | CC BY 4.0 |
| nflverse full play-by-play (`pbp/play_by_play_YYYY`) | every play 1999-2026: scorers, sacks, interceptions, kicks | CC BY 4.0 |
| nflverse `weekly_rosters` (NFL feed) | team, position, jersey, height, weight, birth date, college by week, 2002-2026 | CC BY 4.0 |
| nflverse `snap_counts` (Pro Football Reference) | who played for whom, 2012-2026 | CC BY 4.0 via nflverse |
| nflverse `pfr_advstats` (Pro Football Reference) | season sacks, interceptions, teams, 2018-2026 | CC BY 4.0 via nflverse |
| Box scores: Pro Football Reference, profootballarchives.com, ESPN archive, statscrew.com | spot checks; the three games missing from nflverse | read by hand, 7 pages |

Pro Football Reference, Wikipedia and ESPN's API can't be reached by script from here, and Sports Reference's terms bar bulk scraping, so they were used only for a few page reads.

## What was checked

- **Stats (all stat questions, every answer):** the bank was rebuilt twice, once on the older stat release and once on stats recomputed from play-by-play, and every answer list compared. 5,612 questions, 323,599 answer slots.
- **Teams:** 195,893 answer-team pairs against play-by-play, weekly rosters, snap counts and PFR. From 2002 on, every pair is confirmed. 2,694 pairs from 1999-2001 have no second source (linemen and backups with no stats, before weekly rosters exist); 16,944 pairs are 1980-1998 and can only come from nflverse's season rosters.
- **Colleges:** 25,132 answers. 22,269 confirmed by the draft file, the combine or weekly rosters; 673 are transfer or junior-college schools (accepted on purpose); 2,190 have no second source.
- **Jerseys:** 6,048 checked, all consistent (165 numbers were worn only in 1999-2001, confirmed by those seasons' rosters).
- **Sizes and ages:** 444 height/weight answers and all 52 age-40 answers checked against weekly rosters.
- **Draft:** 8,305 answers against the NFL player file: consistent (differences are the St. Louis Cardinals' team code and Bo Jackson's two drafts, both right).
- **By hand:** every #1 overall pick, every Super Bowl starting quarterback, every Super Bowl-winning coach, Hall of Famers drafted since 1980, and the head coaches of several teams.

## Problems found, and the fix for each

1. **Fumble-return touchdowns were missing.** nflverse's `def_tds` counts interception returns only. About 650 player-games were missing, so players like Sam Hubbard (98-yard playoff return), Malik Jackson and Nick Bolton (Super Bowl), T.J. Watt and Jared Verse were marked wrong on touchdown questions. Fix: `fix_inputs.py` sets each player-game's defensive TDs to the larger of nflverse's count and play-by-play's (`def_tds_pbp.csv`, current season re-read each run).
2. **Three games missing from nflverse's stats:** 1999 week 1 Ravens at Rams, 2000 week 3 Chargers at Chiefs, 2000 week 6 Bills at Dolphins. Season totals for those teams were one game short. Effects: Elvis Grbac's 4,169-yard season, Trace Armstrong's 16.5 sacks, Eric Moulds' 1,326 yards, Isaac Bruce's 12 TD catches, Todd Lyght's 6 interceptions and Keith Newman's 8 sacks were missing; Rodney Harrison and Darren Mickell were wrongly accepted as the 2000 Chargers' sack leaders (John Parrella led with 7, statscrew.com). Fix: `missing_games.csv` (box-score lines) added by `fix_inputs.py`. Two backups who had no other stats that season (Charles Evans 1999, Lew Bush 2000) aren't added.
   - Together, fixes 1 and 2 add 569 answers to 58 questions and drop 2 (list: `results/answer_changes_from_fix_inputs.csv`). Locked days keep their questions; nothing scheduled is lost.
3. **Edge rushers in the wrong position group.** nflverse repeats one career position for every season, so Myles Garrett, Cameron Jordan, Jason Taylor, John Abraham and Trey Hendrickson weren't accepted as "defensive lineman with 10+ sacks", while Shawne Merriman, Aldon Smith and Ryan Kerrigan were. Fix (needs a build change): accept a defender season in a group if either nflverse or the NFL weekly roster lists him there (`defender_groups.csv`, 1,066 seasons). That adds 68 answers to 17 questions and removes none (`results/position_union_additions.csv`). Simply switching to the roster position would also remove answers and drop one scheduled question, so a union is safer.
4. **Two questions with shaky definitions:** "kicker with 3+ game-winning field goals" (day 14) and "17+ tackles for loss" (day 9). The two stat pipelines disagree widely (the older one finds 27 more game-winning kickers, Adam Vinatieri among them), and no free official source settles it. Suggest swapping both out of the schedule.
5. **Small ones:** Jeremy Vujnovich went to Louisiana College, not Louisiana-Lafayette; Codey McElroy's weekly roster says Southeastern Oklahoma, not Oklahoma State; Basil Okoye, Thayer Munford and Solomon Kindley are listed at 315-335 pounds in weekly rosters, under 340.

## Differences that remain after the fixes (all explained)

Comparing the fixed bank with the play-by-play rebuild leaves 42 questions. All of them are one of:
- the three restored games (play-by-play doesn't have them either);
- official totals beating play-by-play's sums, confirmed by box scores: Derrick Alexander 2000 (78-1,391-10), JuJu Smith-Schuster 2018, Deebo Samuel 2021, James Jones 2012, Keyshawn Johnson 2004, Jameson Williams 2024, Ben Roethlisberger 2015 (68.0%), Richard Rodgers' 146-yard game;
- play-by-play's known 1999-2000 gaps (Cris Carter, Willie Jackson, Marshall Faulk).

The older stat release disagrees more often, almost always in 1999-2000 (its sacks and interceptions are incomplete there) or where it's missing returns, punts and kicking for 2012; play-by-play sided with the game's data in every such case.

## Not independently verifiable with free sources

Contracts (Over The Cap only), combine results, trades, Pro Bowl and All-Pro counts (PFR via nflverse only), team rosters before 2002 beyond players with stats, and quarterback connection questions (play-by-play is their source).
