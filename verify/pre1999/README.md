# House Call: checked 1980-1998 lists (for the build to add)

Every fact here was checked against two independent free sources. Nothing was taken from Pro Football Reference or NFL.com tables.

## Files
- leaders_1980_1998.csv: season leaders in rushing yards, receiving yards and interceptions (1980-1998) and sacks (1982-1998; sacks were unofficial before 1982). Ties are listed as separate rows (1992, 1993, 1994 and 1996 interceptions). Sources: Wikipedia's yearly leader lists and statscrew.com's yearly leader pages. All 79 rows agree.
- passing_4000_1980_1998.csv: all 31 4,000-yard passing seasons (none in 1982, 1987 or 1997). Sources: Pro Football Hall of Fame list and statscrew.com. All agree.
- super_bowls_1980_1998.csv: Super Bowls XV-XXXIII: winner, score, loser, starting quarterbacks, MVP and both head coaches. Winners, scores, quarterbacks, MVPs and winning coaches agree across Wikipedia, ESPN and Fox Sports. Losing coaches match Fox Sports' coach list (use them only if needed).
- super_bowl_winning_rosters_1980_1998.csv: 1,136 player seasons (821 different players) on the 19 winning teams. Compared nflverse season rosters with statscrew.com team rosters (games played). Every statscrew player matched an nflverse row, so there are no players in one source only, apart from name spellings and players who never played.

## How to key players
Every row has roster_team (nflverse code), roster_name and birth_date, which point at one row in roster_YYYY.csv. Feed that row to build_data.py's old_pid() so these players get the same id as the existing pre-1999 roster questions. All names are already in data.json's names list except 4 roster spellings on 6 rows (Michael Walter, Jim Covert, David Windham, David Whitmore); old_pid adds them. statscrew's spelling (Mike Walter, Jimbo Covert, Dave Windham, Dave Whitmore) could go in as aliases.

## Roster rule (matches the game's 1999-on Super Bowl question)
- Included: anyone who played a game for the winner that season (in both sources), plus players on the season roster or injured reserve with no games (nflverse status ACT/INA/RES; backup quarterbacks, injured rookies like Marco Rivera 1996).
- Left out: reserve/PUP players with no games and suspended players with no games, the same as the 1999-on rule.
- left_during_season = yes for 47 players who played for the winner but were cut, traded or suspended before the Super Bowl (for example Dave Casper 1980, Curvin Richards 1992, Ken Ruettgers 1996). The 1999-on question counts such players, so they are included. Drop rows with this flag if the question should mean "had a ring".
- 1987 Washington: the strike replacement players are included (note column). Washington gave them Super Bowl rings in 2018 (team site, June 2018).
- Remaining risk: before 1991 the rosters carry no status, so a player cut after a game or two is counted. Rows from those seasons with 3 or fewer games are worth a look (about 30).

## Suggested questions (all count as pre-1999 under era_of, because the latest year in the text is 1998)
| Question | Answers |
|---|---|
| Name a player who won a Super Bowl with the {team} from 1980 to 1998 (49ers, Washington, Cowboys, Raiders, Giants, Broncos, Packers, Bears) | 48-192 each |
| Name a player on a Super Bowl-winning team from 1980 to 1998 | 821 |
| Name a quarterback who started a Super Bowl from 1980 to 1998 | 23 |
| Name a player who led the NFL in interceptions in a season from 1980 to 1998 | 20 |
| Name a quarterback with a 4,000-yard passing season from 1980 to 1998 | 19 (needs minn 19 or lower) |
| Name a Super Bowl MVP from 1980 to 1998 | 17 (minn 12, like hcsb) |
| Name a player who led the NFL in receiving yards in a season from 1980 to 1998 | 14 |
| Name a player who led the NFL in sacks in a season from 1982 to 1998 | 14 |
| Name a player who led the NFL in rushing yards in a season from 1980 to 1998 | 10 (at the 10-answer floor) |
| Name a head coach who won a Super Bowl from 1980 to 1998 | 10 (at the floor) |

Merging a list with its existing "(1999 on)" twin ("1980 on") gives bigger answer lists, but era_of would then treat it as open and it would skip the two-a-drive limit. Keeping "from 1980 to 1998" keeps the limit.
