# House Call: checked AP awards, 1980-2025 (for the build to add)

File: ap_awards_1980_2025.csv, 233 rows: AP Most Valuable Player, Offensive Player of the Year, Defensive Player of the Year, Offensive Rookie of the Year and Defensive Rookie of the Year, seasons 1980-2025 (2025 = awards given Feb 2026).

## Sources
- Source 1: Wikipedia's AP award lists.
- Source 2: MVP: ESPN's all-time MVP list (1980-2024) and NFL.com's 2025 honors list. The other four awards: AP wire lists of past winners (wtop.com, Feb 2026).
- Source 3 (added Dec 24): Pro Football Network's lists (Offensive Player of the Year, both Rookie of the Year awards, 1980-2024; Defensive Player of the Year 1980-1999), Spotrac (Defensive Player of the Year 2000-2023) and NFL.com's 2025 honors list (all 2025 winners). Only 2024 Defensive Player of the Year (Patrick Surtain II) has two sources, not three.
- Every row agrees in all its sources, except one.
- 1986 Defensive Rookie of the Year is Leslie O'Neal only. The AP wire list on wtop.com shows John Offerdahl, but Wikipedia, Pro Football Reference and Pro Football Network all give O'Neal, with Offerdahl as runner-up. The earlier Offerdahl row is removed. That wire list's other 185 rows all agree with Wikipedia and with the third source where there is one.
- Co-winners: MVP 1997 (Brett Favre, Barry Sanders), MVP 2003 (Peyton Manning, Steve McNair), Defensive Rookie 1980 (Buddy Curry, Al Richardson).

## How to key players
Each row has roster_team, roster_name and birth_date pointing at one row of roster_YYYY.csv (team-filtered, so namesakes like the two Mark Carriers, Chris Johnsons, Adrian Petersons, Michael Thomases and Lamar Jacksons are kept apart), plus gsis_id where the roster has one. For 1980s rows without a gsis_id, use old_pid() as with the pre-1999 lists.
Name spellings: data.json lists 2024's winner as "Pat Surtain II" and 2018's Defensive Rookie as "Shaquille Leonard" (same gsis 00-0034846). "Patrick Surtain II" and "Darius Leonard" (his name when he won) are worth adding as aliases.

## Suggested questions
| Question | Answers |
|---|---|
| Name a player who won AP MVP (1980 on) | 32 |
| Name an AP Offensive Player of the Year (1980 on) | 38 |
| Name an AP Defensive Player of the Year (1980 on) | 35 |
| Name an AP Offensive Rookie of the Year (1980 on) | 46 |
| Name an AP Defensive Rookie of the Year (1980 on) | 47 |

These span both eras, so "(1980 on)" makes era_of call them open, the same as the draft questions. A good rarity value is the number of times a player won (Peyton Manning has 5 MVPs).
