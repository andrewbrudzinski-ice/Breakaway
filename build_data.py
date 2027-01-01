# Builds House Call's question bank from nflverse season stats (CC BY 4.0).
import unicodedata, csv, json, math, sys, unicodedata, re, os, hashlib, random
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from collections import defaultdict, Counter
DL = sys.argv[1]; OUT = sys.argv[2]
SCHED = sys.argv[3] if len(sys.argv) > 3 else None  # persistent schedule file (keeps past days' questions fixed)
TODAY = datetime.now(ZoneInfo('America/Detroit')).date()
CUR = int(os.environ.get('BREAKAWAY_SEASON') or (TODAY.year if TODAY.month >= 9 else TODAY.year - 1))  # current season
TEAM = {'ARI':'Cardinals','ATL':'Falcons','BAL':'Ravens','BUF':'Bills','CAR':'Panthers','CHI':'Bears','CIN':'Bengals','CLE':'Browns','DAL':'Cowboys','DEN':'Broncos','DET':'Lions','GB':'Packers','HOU':'Texans','IND':'Colts','JAX':'Jaguars','KC':'Chiefs','LV':'Raiders','OAK':'Raiders','LAC':'Chargers','SD':'Chargers','LA':'Rams','LAR':'Rams','STL':'Rams','MIA':'Dolphins','MIN':'Vikings','NE':'Patriots','NO':'Saints','NYG':'Giants','NYJ':'Jets','PHI':'Eagles','PIT':'Steelers','SEA':'Seahawks','SF':'49ers','TB':'Buccaneers','TEN':'Titans','WAS':'Washington',
        'ARZ':'Cardinals','BLT':'Ravens','CLV':'Browns','HST':'Texans','SL':'Rams'}  # older roster files use these codes
PFR = {'NWE':'Patriots','GNB':'Packers','TAM':'Buccaneers','NOR':'Saints','KAN':'Chiefs','SDG':'Chargers','SFO':'49ers','RAM':'Rams','RAI':'Raiders',
       'PHO':'Cardinals','LVR':'Raiders','CRD':'Cardinals','CLT':'Colts','HTX':'Texans','OTI':'Titans','RAV':'Ravens'}
def norm(s):
    s = unicodedata.normalize('NFD', s or '').encode('ascii', 'ignore').decode().lower()
    s = re.sub(r"[.'`]", '', s); s = re.sub('[^a-z0-9]+', ' ', s).strip()
    return ' '.join(w for w in s.split() if w not in ('jr', 'sr', 'ii', 'iii', 'iv'))
def fr(code, y):
    # franchise for a team code in a given year (Houston Oilers -> Titans, St. Louis Cardinals -> Cardinals, Baltimore Colts -> Colts)
    if code == 'STL': return 'Cardinals' if y <= 1987 else 'Rams'
    if code == 'HOU': return 'Titans' if y <= 1996 else 'Texans'
    if code == 'BAL': return 'Colts' if y <= 1983 else 'Ravens'
    if code == 'LA': return 'Rams'
    return TEAM.get(code) or PFR.get(code) or ''
def f(x):
    try: return float(x) if x not in ('', 'NA') else 0.0
    except: return 0.0
players = {}
for r in csv.DictReader(open(f'{DL}/players.csv', encoding='utf-8')):
    players[r['gsis_id']] = r
pfr_row = {r['pfr_id']: r for r in players.values() if r.get('pfr_id')}
COLFIX = {'Miami (Fla.)': 'Miami', 'Miami (FL)': 'Miami', 'Miami, O.': 'Miami (Ohio)', 'Miami (OH)': 'Miami (Ohio)', 'Central Florida': 'UCF', 'Brigham Young': 'BYU',
          'Texas Christian': 'TCU', 'Southern Methodist': 'SMU', 'Nevada-Las Vegas': 'UNLV', 'Alabama-Birmingham': 'UAB', 'Southern California': 'USC',
          'Louisiana State': 'LSU', 'North Carolina State': 'N.C. State', 'Louisiana': 'Louisiana-Lafayette', 'Ohio U.': 'Ohio', 'Middle Tennessee': 'Middle Tennessee State'}
PCOL = {'00-0030629': ['Louisiana College'],  # Jeremy Vujnovich: the player file says Louisiana (Lafayette)
        '00-0034735': ['Oklahoma State', 'Southeastern Oklahoma State']}  # Codey McElroy: basketball at Oklahoma State, football at Southeastern Oklahoma
# schools a transfer left that players.csv drops (it keeps the last one): Justin Fields at Georgia, Tyree Wilson at Texas A&M
PCOL_ADD = {'00-0038541': ['Texas A&M'], '00-0040880': ['Texas A&M'], '00-0038117': ['Nebraska'], '00-0039147': ['Colorado'], '00-0036825': ['Florida'],
            '00-0036934': ['UCLA'], '00-0035693': ['Georgia'], '00-0036945': ['Georgia'], '00-0037299': ['Texas'], '00-0037663': ['Georgia']}
def colleges(pid):
    if pid in PCOL: return list(PCOL[pid])
    if isinstance(pid, str) and pid.startswith('X:') and pid[2:] in pfr_row: pid = pfr_row[pid[2:]].get('gsis_id') or pid  # a no-stat player's id
    if isinstance(pid, str) and pid.startswith('X:') and pid[2:] in players: pid = pid[2:]
    out = list(PCOL_ADD.get(pid, []))
    for c in (players.get(pid, {}).get('college_name') or '').replace('&amp;', '&').split(';'):  # "Texas A&amp;M" was splitting at the ;
        c = c.strip()
        c = COLFIX.get(c, c)
        if c and c.upper() not in ('NA', 'N/A', 'NONE', 'UNKNOWN') and c not in out: out.append(c)
    return out
seasons = defaultdict(list)  # pid -> list of season rows
names = {}
_rteam = {}
pnorm0 = lambda x: re.sub('[^a-z]', '', (x or '').lower())
for y in range(1999, CUR + 1):
    if not os.path.exists(f'{DL}/reg_{y}.csv'): continue
    for r in csv.DictReader(open(f'{DL}/reg_{y}.csv', encoding='utf-8')):
        if f(r['games']) < 1: continue
        t = TEAM.get(r['recent_team'])
        if not t and r['player_id']:  # a blank team (Steve Bono, 1999): take that season's roster team
            if y not in _rteam:
                _rteam[y] = {}
                if os.path.exists(f'{DL}/roster_{y}.csv'):
                    for rr in csv.DictReader(open(f'{DL}/roster_{y}.csv', encoding='utf-8')): _rteam[y].setdefault(rr['gsis_id'], rr['team'])
            t = TEAM.get(_rteam[y].get(r['player_id'], ''))
        if not t: continue
        pid = r['player_id']
        names[pid] = r['player_display_name'] or r['player_name']
        pos = r['position'] or players.get(pid, {}).get('position', '')
        pg = r['position_group'] or players.get(pid, {}).get('position_group', '')
        d = dict(y=y, team=t, pos=pos, pg=pg, g=f(r['games']),
            att=f(r['attempts']), pyd=f(r['passing_yards']), ptd=f(r['passing_tds']),
            car=f(r['carries']), ryd=f(r['rushing_yards']), rtd=f(r['rushing_tds']),
            rec=f(r['receptions']), recyd=f(r['receiving_yards']), rectd=f(r['receiving_tds']),
            sk=f(r['def_sacks']), di=f(r['def_interceptions']), tk=f(r['def_tackles_solo'])+f(r['def_tackle_assists']),
            ff=f(r['def_fumbles_forced']), dtd=f(r['def_tds']), sttd=f(r['special_teams_tds']),
            fgm=f(r['fg_made']), fg50=f(r['fg_made_50_59'])+f(r['fg_made_60_']), pat=f(r['pat_made']),
            ppr=f(r['fantasy_points_ppr']), pint=f(r.get('passing_interceptions') or r.get('interceptions') or ''),
            ret=f(r.get('punt_returns', '')) + f(r.get('kickoff_returns', '')),
            comp=f(r.get('completions', '')), tfl=f(r.get('def_tackles_for_loss', '')), pd=f(r.get('def_pass_defended', '')), qbh=f(r.get('def_qb_hits', '')),
            gwfg=f(r.get('gwfg_made', '')), fglong=f(r.get('fg_long', '')), fg60=f(r.get('fg_made_60_', '')), ptlong=f(r.get('pt_long', '')),
            pty=f(r.get('pt_yards', '')), pta=f(r.get('pt_att', '')), kry=f(r.get('kickoff_return_yards', '')), pry=f(r.get('punt_return_yards', '')),
            r40=f(r.get('rushing_40', '')), w40=f(r.get('receiving_40', '')), p40=f(r.get('passing_40', '')), tgt=f(r.get('targets', '')),
            sksuf=f(r.get('sacks_suffered', '')), fum=f(r.get('fumbles_total', '')))
        d['val'] = max(d['ppr'],0) + d['sk']*8 + d['di']*10 + d['tk']*0.45 + d['ff']*5 + d['dtd']*15 + d['fgm']*3 + d['pat']*0.5 + d['g']*1.5
        seasons[pid].append(d)

def valof(d): return max(d['ppr'],0) + d['sk']*8 + d['di']*10 + d['tk']*0.45 + d['ff']*5 + d['dtd']*15 + d['fgm']*3 + d['pat']*0.5 + d['g']*1.5
# positions by season (1999 on): rosters list what a player was that year (Jordan Matthews a receiver, Taysom Hill a quarterback some years).
# Only QB, RB, WR and TE are taken from rosters; a roster's fullback or returner keeps the stats position (Chris Cooley, Devin Hester).
rfb = set(); rpos = {}; rgrp = defaultdict(set); rgy = defaultdict(set); rosternames = defaultdict(set)  # rgrp: every position group a player was listed at, any season; rgy: by season
GRP = {'QB': 'QB', 'RB': 'RB', 'FB': 'RB', 'HB': 'RB', 'WR': 'WR', 'TE': 'TE', 'LB': 'LB', 'OLB': 'LB', 'ILB': 'LB', 'MLB': 'LB', 'DL': 'DL', 'DE': 'DL', 'DT': 'DL', 'NT': 'DL',
       'DB': 'DB', 'CB': 'DB', 'S': 'DB', 'SS': 'DB', 'FS': 'DB', 'OL': 'OL', 'T': 'OL', 'G': 'OL', 'C': 'OL', 'OT': 'OL', 'OG': 'OL', 'K': 'SPEC', 'P': 'SPEC', 'LS': 'SPEC', 'SPEC': 'SPEC'}
for y in range(1999, CUR + 1):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        if r['gsis_id'] and r.get('full_name'): rosternames[r['gsis_id']].add(r['full_name'])
        if r['gsis_id'] and r['status'] in ('ACT', 'INA', 'RES') and GRP.get(r['position']): rgrp[r['gsis_id']].add(GRP[r['position']]); rgy[(r['gsis_id'], y)].add(GRP[r['position']])
        elif r['gsis_id'] and GRP.get(r['position']) in ('DL', 'LB', 'DB') and not rgy.get((r['gsis_id'], y)): rgy[(r['gsis_id'], y)].add(GRP[r['position']])  # a suspended season still says DE (Myles Garrett 2019)
        if r['gsis_id'] and r['position'] == 'FB': rfb.add((r['gsis_id'], y))
        if r['gsis_id'] and r['position'] in ('QB', 'RB', 'WR', 'TE') and ((r['gsis_id'], y) not in rpos or r['status'] == 'ACT'): rpos[(r['gsis_id'], y)] = r['position']
# this season's weekly rows list the position a player is playing now (Travis Hunter at corner as well as receiver)
for r in csv.DictReader(open(f'{DL}/weekly_all.csv', encoding='utf-8')):
    if r['season'] == str(CUR) and r['player_id'] and GRP.get(r['position_group']) in ('DL', 'LB', 'DB'):
        rgrp[r['player_id']].add(GRP[r['position_group']])
def pgroups(pid):
    gs = {GRP.get(s_['pg'], s_['pg']) for s_ in seasons.get(pid, [])} | rgrp.get(pid, set())
    pg_ = players.get(pid, {}).get('position_group')
    if not gs and pg_: gs = {pg_}
    return gs
pos_fixed = 0
# converted players the files still list at the old position (twenty-agent audit: Ernest Wilford signed as a Jaguars tight end in 2009)
POS_FIX = {('00-0022901', 2009): 'TE', ('00-0022901', 2010): 'TE', ('00-0032200', 2022): 'RB', ('00-0032200', 2023): 'RB'}  # Wilford TE; Ty Montgomery the Patriots' third-down back
for pid, ss in seasons.items():
    for d in ss:
        p_ = rpos.get((pid, d['y']))
        d['pos0'] = d['pos']
        if p_ and p_ != d['pos'] and not (p_ == 'RB' and d['pos'] in ('FB', 'HB')):
            d['pos'] = p_; d['pg'] = p_; pos_fixed += 1
        if (pid, d['y']) in rfb and d['pos'] in ('TE', 'LS') and d['car'] >= 1: d['pos'] = 'FB'; d['pg'] = 'RB'; pos_fixed += 1
        if (pid, d['y']) in POS_FIX: d['pos'] = d['pg'] = POS_FIX[(pid, d['y'])]; pos_fixed += 1
print('positions taken from rosters:', pos_fixed)
# defenders: the stats file repeats one career position every season (Myles Garrett and Cameron Jordan show as linebackers),
# so a defender season counts in every group his stats or that season's roster list him at
for pid, ss in seasons.items():
    for d in ss:
        d['pgs'] = {GRP.get(d['pg'], d['pg'])} | {g for g in rgy.get((pid, d['y']), ()) if g in ('DL', 'LB', 'DB')}
        # linebacker questions go by that season's roster when it has one: the stats file calls Myles Garrett and Trey Hendrickson linebackers
        rg_ = {g for g in rgy.get((pid, d['y']), ()) if g in ('DL', 'LB', 'DB')}
        d['pgr'] = rg_ or {GRP.get(d['pg'], d['pg'])}
# official season totals where the play-by-play source differs (three 1999-2000 games are missing from it, and a few plays are scored differently)
OFFICIAL = {('Ty Law', 2005, 'Jets'): dict(sk=0), ('Howard Green', 2009, 'Jets'): dict(sk=0), ('Brad Kassell', 2004, 'Titans'): dict(sk=0),
            ('Marquis Cooper', 2005, 'Buccaneers'): dict(sk=0), ('Jared DeVries', 2007, 'Lions'): dict(sk=6.5), ('Shaun Rogers', 2007, 'Lions'): dict(sk=7),
            ('Dewayne White', 2006, 'Buccaneers'): dict(sk=5), ('Ellis Wyms', 2006, 'Buccaneers'): dict(sk=5), ('Greg Spires', 2006, 'Buccaneers'): dict(sk=5),
            ('Raynoch Thompson', 2003, 'Cardinals'): dict(sk=3), ('Vonnie Holliday', 2006, 'Dolphins'): dict(sk=7), ('Shaun Ellis', 2004, 'Jets'): dict(sk=11),
            ('Shaun Ellis', 2008, 'Jets'): dict(sk=8), ('Justin Smith', 2004, 'Bengals'): dict(sk=8), ('Greg Spires', 2004, 'Buccaneers'): dict(sk=8),
            ('Chad Brown', 2003, 'Seahawks'): dict(sk=7), ('Chike Okeafor', 2005, 'Cardinals'): dict(sk=7.5), ('LaMarr Woodley', 2010, 'Steelers'): dict(sk=10),
            ('Tully Banta-Cain', 2009, 'Patriots'): dict(sk=10), ('Bobby McCray', 2006, 'Jaguars'): dict(sk=10), ('Raheem Brock', 2010, 'Seahawks'): dict(sk=9),
            ('Terrell Suggs', 2003, 'Ravens'): dict(sk=12), ('Tony Gilbert', 2006, 'Jaguars'): dict(sk=1), ('Montavious Stanley', 2006, 'Jaguars'): dict(sk=0.5),
            ('Ian Gold', 2004, 'Buccaneers'): dict(sk=0.5), ('Jermaine Phillips', 2004, 'Buccaneers'): dict(sk=1), ('Deshea Townsend', 2004, 'Steelers'): dict(di=4),
            ('Brad Maynard', 2002, 'Bears'): dict(ptlong=75),  # his 75-yard punt had a penalty enforced after the return
            ('Marshall Faulk', 1999, 'Rams'): dict(recyd=1048), ('Kurt Warner', 1999, 'Rams'): dict(pyd=4353, ptd=41), ('Isaac Bruce', 1999, 'Rams'): dict(recyd=1165),
            ('Kevin Carter', 1999, 'Rams'): dict(sk=17), ('Mike Anderson', 2000, 'Broncos'): dict(ryd=1487), ('Jamal Lewis', 2003, 'Ravens'): dict(ryd=2066),
            # twenty-agent audit (official totals, PFR and NFL.com): Boldin's 1,402 yards, Bell's 85 catches, pre-2010 sacks the play-by-play runs short on
            ('Anquan Boldin', 2005, 'Cardinals'): dict(recyd=1402), ("Le'Veon Bell", 2017, 'Steelers'): dict(rec=85), ('Cory Redding', 2006, 'Lions'): dict(sk=8),
            ('Jevon Kearse', 2003, 'Titans'): dict(sk=9.5), ('Greg Ellis', 2003, 'Cowboys'): dict(sk=8)}
OFF_USED = set()
for pid, ss in seasons.items():
    for d in ss:
        o = OFFICIAL.get((names.get(pid), d['y'], d['team']))
        if o: d.update(o); d['val'] = valof(d); OFF_USED.add((names.get(pid), d['y'], d['team']))
# mid-season trades: the season file credits a whole season to the last team, so team questions use each team's own games from the weekly file
WK = ('pyd', 'ptd', 'ryd', 'rtd', 'rec', 'recyd', 'rectd', 'sk', 'di', 'fgm', 'sttd', 'dtd', 'car', 'att')
WKC = dict(pyd='passing_yards', ptd='passing_tds', ryd='rushing_yards', rtd='rushing_tds', rec='receptions', recyd='receiving_yards', rectd='receiving_tds',
           sk='def_sacks', di='def_interceptions', fgm='fg_made', sttd='special_teams_tds', dtd='def_tds', car='carries', att='attempts')
wk = defaultdict(lambda: defaultdict(lambda: defaultdict(float)))
for r in csv.DictReader(open(f'{DL}/weekly_all.csv', encoding='utf-8')):
    if r['season_type'] != 'REG': continue
    t = TEAM.get(r['team'] or r['recent_team'])
    if not t: continue
    a = wk[(r['player_id'], int(r['season']))][t]; a['g'] += 1
    for k_, c_ in WKC.items(): a[k_] += f(r.get(c_, ''))
HAVE_CAR = 'carries' in open(f'{DL}/weekly_all.csv', encoding='utf-8').readline()
tsplit = {}; n_split = 0
for pid, ss in seasons.items():
    rows = []
    for d in ss:
        w_ = wk.get((pid, d['y']))
        if not w_ or len(w_) < 2: rows.append(d); continue
        gsum = sum(a['g'] for a in w_.values()); n_split += 1
        for t, a in w_.items():
            sh = a['g'] / gsum; nd = dict(d, team=t)
            for k_ in ('g', 'att', 'car', 'tk', 'ff', 'pat', 'fg50', 'ppr', 'pint'): nd[k_] = d[k_] * sh
            for k_ in WK: nd[k_] = a[k_]
            if not HAVE_CAR: nd['car'] = d['car'] * sh; nd['att'] = d['att'] * sh  # an older weekly file without carries
            if a['pyd'] or a['ptd']: nd['att'] = max(nd['att'], 1)
            if a['ryd'] or a['rtd']: nd['car'] = max(nd['car'], 1)
            nd['val'] = valof(nd); rows.append(nd)
    tsplit[pid] = rows
print('traded seasons split by team:', n_split)
# official totals for split seasons too (Ty Law's and Ian Gold's rows are team rows), adding a row where the data has none for that team
for (nm_, y_, t_), o in OFFICIAL.items():
    for pid, rows in tsplit.items():
        if names.get(pid) != nm_ or not any(d['y'] == y_ for d in rows): continue
        hit = [d for d in rows if d['y'] == y_ and d['team'] == t_]
        if not hit:
            base = next(d for d in rows if d['y'] == y_); nd = {k: (0 if isinstance(v, (int, float)) and k not in ('y',) else v) for k, v in base.items()}
            nd.update(y=y_, team=t_); rows.append(nd); hit = [nd]
        for d in hit: d.update(o); d['val'] = valof(d)
# touchdowns by kind from play-by-play (verify/td_kinds.csv, this season from td_kinds_cur.csv): returns, blocked kicks, kick-coverage
# recoveries and an offense recovering its own fumble. The season files lump the first three together as special-teams TDs.
TDK = defaultdict(Counter)
HERE_ = os.path.dirname(os.path.abspath(__file__))
for fp_ in (os.path.join(HERE_, 'verify', 'td_kinds.csv'), f'{DL}/td_kinds_cur.csv'):
    if not os.path.exists(fp_): print('no touchdown kinds file:', fp_); continue
    for r in csv.DictReader(open(fp_, encoding='utf-8')):
        if r['season_type'] != 'REG' or (fp_.endswith('_cur.csv') and int(r['season']) != CUR) or (not fp_.endswith('_cur.csv') and int(r['season']) == CUR): continue
        t_ = TEAM.get(r['team'])
        if t_: TDK[(r['gsis_id'], int(r['season']), t_)][r['kind']] += 1
HAVE_TDK = bool(TDK); HAVE_CUR = any(y_ == CUR for (_, y_, _) in TDK)
TDKY = defaultdict(Counter)
for (g_, y_, t_), c_ in TDK.items(): TDKY[(g_, y_)].update(c_)
def tdk_set(d, c_):
    for k_ in ('ret', 'blk', 'cov', 'ofr'): d[k_ + '_td'] = c_.get(k_, 0)
for pid, ss in seasons.items():
    for d in ss: tdk_set(d, TDKY.get((pid, d['y']), {}))
for pid, rows in tsplit.items():
    if len({d['team'] for d in rows if d['y'] == rows[0]['y']}) or True:
        for d in rows:
            if sum(1 for e in rows if e['y'] == d['y']) > 1: tdk_set(d, TDK.get((pid, d['y'], d['team']), {}))
def ALLT(s):  # every touchdown a player scored except passing ones
    if HAVE_TDK and (HAVE_CUR or s['y'] != CUR): return s['rtd'] + s['rectd'] + s['dtd'] + s.get('ret_td', 0) + s.get('blk_td', 0) + s.get('cov_td', 0) + s.get('ofr_td', 0)
    return s['rtd'] + s['rectd'] + s['dtd'] + s['sttd']
RETTD = lambda s: s.get('ret_td', 0) if HAVE_TDK and (HAVE_CUR or s['y'] != CUR) else s['sttd']
# ---- draft picks, combine, trades, playoffs (all nflverse release files, CC BY 4.0) ----
pfr2g = {r['pfr_id']: g for g, r in players.items() if r.get('pfr_id')}
draft = [r for r in csv.DictReader(open(f'{DL}/draft_picks.csv', encoding='utf-8'))]
extra_fame = defaultdict(float)
def person(gsis, pfr, name):
    """Return an id for this person, adding a name-only entry if they never recorded a stat."""
    if gsis and gsis in seasons: return gsis
    if pfr and pfr2g.get(pfr) in seasons: return pfr2g[pfr]
    if not pfr and gsis: pfr = players.get(gsis, {}).get('pfr_id', '')  # one person, one id: X:<pfr> whichever id the caller had (Goolsby)
    if not gsis and pfr: gsis = pfr2g.get(pfr, '')
    if gsis and gsis in seasons: return gsis
    key = 'X:' + (pfr or gsis or name)
    if key not in names: names[key] = name; seasons.setdefault(key, [])
    return key
# supplemental-draft picks (USFL and college players who came in outside the regular draft), typed from general football knowledge.
# pick 0: they were first-round picks of the supplemental draft, not #1 overall picks of a regular draft.
SUPP = [(1984, 1, 'TAM', 'Steve Young', 'QB', 'YounSt00', 'TRUE', 7), (1984, 1, 'HOU', 'Mike Rozier', 'RB', 'RoziMi00', 'FALSE', 2),
        (1984, 1, 'NYG', 'Gary Zimmerman', 'T', 'ZimmGa00', 'TRUE', 7), (1984, 1, 'PHI', 'Reggie White', 'DE', 'WhitRe00', 'TRUE', 13),
        (1985, 1, 'CLE', 'Bernie Kosar', 'QB', 'KosaBe00', 'FALSE', 1), (1987, 1, 'SEA', 'Brian Bosworth', 'LB', 'BoswBr20', 'FALSE', 0),
        (1987, 4, 'PHI', 'Cris Carter', 'WR', 'CartCr00', 'TRUE', 8), (1989, 1, 'DEN', 'Bobby Humphrey', 'RB', 'HumpBo00', 'FALSE', 1),
        (1989, 1, 'DAL', 'Steve Walsh', 'QB', 'WalsSt00', 'FALSE', 0), (1989, 1, 'PHO', 'Timm Rosenbach', 'QB', 'RoseTi00', 'FALSE', 0),
        (1990, 1, 'NYJ', 'Rob Moore', 'WR', 'MoorRo00', 'FALSE', 2), (1992, 1, 'NYG', 'Dave Brown', 'QB', 'BrowDa00', 'FALSE', 0),
        # added Dec 23 from the ten-agent audit (1984 USFL/CFL supplemental draft and later ones; Pro Bowls per the audit's sources)
        (1984, 1, 'SDG', 'Lee Williams', 'DE', 'WillLe01', 'FALSE', 2), (1984, 1, 'CLE', 'Kevin Mack', 'RB', 'MackKe00', 'FALSE', 2),
        (1984, 1, 'NWE', 'Ricky Sanders', 'WR', 'SandRi00', 'FALSE', 0), (1984, 1, 'RAM', 'William Fuller', 'DE', 'FullWi00', 'FALSE', 4),
        (1984, 1, 'NOR', 'Vaughan Johnson', 'LB', 'JohnVa01', 'FALSE', 4), (1984, 1, 'CLE', 'Mike Johnson', 'LB', 'JohnMi00', 'FALSE', 2),
        (1984, 2, 'NOR', 'Mel Gray', 'RB', 'GrayMe00', 'FALSE', 4), (1984, 2, 'WAS', 'Gary Clark', 'WR', 'ClarGa00', 'FALSE', 4),
        (1984, 2, 'CLE', 'Gerald McNeil', 'WR', 'McNeGe00', 'FALSE', 1), (1984, 3, 'WAS', 'Clarence Verdin', 'WR', 'VerdCl00', 'FALSE', 2),
        (1981, 1, 'NOR', 'Dave Wilson', 'QB', 'WilsDa00', 'FALSE', 0), (1998, 2, 'GNB', 'Mike Wahle', 'G', 'WahlMi55', 'FALSE', 1),
        (1998, 2, 'SDG', 'Jamal Williams', 'DT', 'WillJa99', 'FALSE', 3), (2006, 3, 'CIN', 'Ahmad Brooks', 'LB', 'BrooAh21', 'FALSE', 1),
        (2009, 3, 'WAS', 'Jeremy Jarmon', 'DE', 'JarmJe99', 'FALSE', 0), (2011, 3, 'OAK', 'Terrelle Pryor', 'QB', 'PryoTe00', 'FALSE', 0),
        (2012, 2, 'CLE', 'Josh Gordon', 'WR', 'GordJo02', 'FALSE', 1),
        # twenty-agent audit (Wikipedia 1984 supplemental draft list and the Hall of Fame's; ESPN for Beal): the rest of the scheduled teams' picks.
        # Peace, Hobart and Alphonso Williams never played in the NFL, so they carry a made-up id that only names them.
        (1984, 1, 'KAN', 'Mark Adickes', 'G', '00-0000083', 'FALSE', 0), (1984, 1, 'DEN', 'Freddie Gilbert', 'DE', 'Freddie Gilbert|1962-04-08', 'FALSE', 0),
        (1984, 1, 'BUF', 'Dwight Drane', 'DB', '00-0004521', 'FALSE', 0), (1984, 1, 'CIN', 'Wayne Peace', 'QB', 'SUPP-PeacWa', 'FALSE', 0),
        (1984, 1, 'NYJ', 'Ken Hobart', 'QB', 'SUPP-HobaKe', 'FALSE', 0), (1984, 1, 'DET', 'Alphonso Williams', 'WR', 'SUPP-WillAl', 'FALSE', 0),
        (1984, 2, 'DET', 'George Jamison', 'LB', '00-0008267', 'FALSE', 0), (2018, 3, 'NYG', 'Sam Beal', 'CB', 'BealSa00', 'FALSE', 0)]
# their colleges and the career numbers that cross a question's line (two sources each: statscrew and Wikipedia / the audit's PFR reads)
SUPP_X = {'YounSt00': dict(college='BYU', pass_yards='33124', pass_tds='232', rush_yards='4239'), 'RoziMi00': dict(college='Nebraska', rush_yards='4462'),
          'ZimmGa00': dict(college='Oregon'), 'WhitRe00': dict(college='Tennessee', def_sacks='198'), 'KosaBe00': dict(college='Miami (FL)', pass_yards='23301', pass_tds='124'),
          'BoswBr20': dict(college='Oklahoma'), 'CartCr00': dict(college='Ohio St.', rec_yards='13899'), 'HumpBo00': dict(college='Alabama'),
          'WalsSt00': dict(college='Miami (FL)'), 'RoseTi00': dict(college='Washington St.'), 'MoorRo00': dict(college='Syracuse', rec_yards='9368'),
          'BrowDa00': dict(college='Duke'), 'WillLe01': dict(college='Bethune-Cookman', def_sacks='82.5'), 'MackKe00': dict(college='Clemson', rush_yards='5123'),
          'SandRi00': dict(college='Texas St.', rec_yards='6477'), 'FullWi00': dict(college='North Carolina', def_sacks='100.5'), 'JohnVa01': dict(college='North Carolina St.'),
          'JohnMi00': dict(college='Virginia Tech'), 'GrayMe00': dict(college='Purdue'), 'ClarGa00': dict(college='James Madison', rec_yards='10856'),
          'McNeGe00': dict(college='Baylor'), 'VerdCl00': dict(college='Louisiana-Lafayette'), 'WilsDa00': dict(college='Illinois'), 'WahlMi55': dict(college='Navy'),
          'WillJa99': dict(college='Oklahoma St.'), 'BrooAh21': dict(college='Virginia'), 'JarmJe99': dict(college='Kentucky'), 'PryoTe00': dict(college='Ohio St.'),
          'GordJo02': dict(college='Baylor')}
have_pfr = {r['pfr_player_id'] for r in draft}
for y_, rd_, tm_, nm_, ps_, pf_, hof_, pb_ in SUPP:
    if pf_ in have_pfr and pf_: continue
    g_ = (pfr_row.get(pf_) or {}).get('gsis_id', '')
    if pf_.startswith('00-'): g_, pf_ = pf_, ''   # an id from the old rosters, so the pick and the roster rows are one person
    to_ = (players.get(g_, {}).get('last_season') or '').split('.')[0]   # a 'to' year spreads his career value over his seasons (Kosar isn't worth a career a season)
    draft.append({k_: '' for k_ in draft[0]} | dict(season=str(y_), round=str(rd_), pick='0', team=tm_, gsis_id=g_, pfr_player_id=pf_, pfr_player_name=nm_, to=to_,
                                                    hof=hof_, position=ps_, probowls=str(pb_), allpro='0', college='', supp='1') | SUPP_X.get(pf_, {}))
dp = {}; dps = defaultdict(list)
for r in draft:
    r['car_av'] = r['car_av'] or r['w_av']  # the draft file's car_av column is empty; w_av is the career value
    pid = person(r['gsis_id'], r['pfr_player_id'], r['pfr_player_name'])
    r['pid'] = pid; dp[pid] = r; dps[pid].append(r)  # a player drafted twice (Bo Jackson) keeps both drafts
    yr = int(r['season']); pk = int(r['pick']) if r['pick'].isdigit() else 300
    if yr >= CUR - 2: extra_fame[pid] += max(0, 260 - pk) * 1.5
    extra_fame[pid] += f(r['probowls'])*150 + f(r['allpro'])*300 + (2000 if r['hof'] == 'TRUE' else 0) + f(r['car_av'])*4
# undrafted stars: the draft file is where honors come from, so these men had none (twenty-agent audit; Pro Bowls per PFR and Wikipedia)
UNDRAFTED_HONORS = [('Kurt Warner', 4, True), ('Warren Moon', 9, True), ('Tony Romo', 4, False), ('Antonio Gates', 8, True), ('Jeff Saturday', 6, False),
    ('Brian Waters', 6, False), ('Jason Peters', 9, False), ('James Harrison', 5, False), ('Wes Welker', 5, False), ('Cameron Wake', 5, False),
    ('London Fletcher', 4, False), ('Arian Foster', 4, False), ('Priest Holmes', 3, False), ('Adam Vinatieri', 3, False), ('Rod Smith', 3, False),
    ('Chris Harris Jr.', 4, False), ('John Randle', 7, True), ('Sam Mills', 5, True), ('Nate Newton', 6, False)]
_und = {r['display_name']: g for g, r in players.items() if not r.get('draft_number') and not r.get('draft_round')}
UND_CAV = {}
for nm_, pb_, hof_ in UNDRAFTED_HONORS:
    g_ = _und.get(nm_) or next((g for g, r in players.items() if r['display_name'] == nm_), None)
    if not g_: print('undrafted honors: no player', nm_); continue
    pid_ = person(g_, players[g_].get('pfr_id', ''), nm_)
    if pid_ in dp: continue   # the draft file already counts his honors
    extra_fame[pid_] += pb_ * 150 + (2000 if hof_ else 0)
    UND_CAV[pid_] = pb_ * 12 + (40 if hof_ else 0)   # rough career value from his honors, for the awards order
post = defaultdict(list)
for y in range(1999, CUR + 1):
    if not os.path.exists(f'{DL}/post_{y}.csv'): continue
    for r in csv.DictReader(open(f'{DL}/post_{y}.csv', encoding='utf-8')):
        t = TEAM.get(r['recent_team'])
        if not t or f(r['games']) < 1: continue
        pid = person(r['player_id'], '', r['player_display_name'])
        post[pid].append(dict(y=y, team=t, pos=r['position'], pg=r['position_group'], att=f(r['attempts']), ptd=f(r['passing_tds']),
            td=f(r['rushing_tds'])+f(r['receiving_tds'])+f(r['def_tds'])+f(r['special_teams_tds']), sk=f(r['def_sacks']), di=f(r['def_interceptions']),
            yd=f(r['passing_yards'])+f(r['rushing_yards'])+f(r['receiving_yards']),
            rtd=f(r['rushing_tds']), rectd=f(r['receiving_tds']), dtd=f(r['def_tds']), sttd=f(r['special_teams_tds'])))
        extra_fame[pid] += 25 * f(r['games'])
# playoff rows for the 'ever did' questions (twenty-agent audit: Kevin Dyson, Ron Dixon, Joe Mixon, Cooper DeJean, Kam Chancellor)
POSTX = defaultdict(list)
for pid, ps_ in post.items():
    for d in ps_:
        g_ = GRP.get(d['pg'], d['pg'])
        POSTX[pid].append(dict(y=d['y'], team=d['team'], pos=d['pos'], pos0=d['pos'], pg=d['pg'], pgs={g_} | {x for x in rgy.get((pid, d['y']), ()) if x in ('DL', 'LB', 'DB')},
                               ptd=d['ptd'], rtd=d['rtd'], rectd=d['rectd'], dtd=d['dtd'], sttd=d['sttd'], ret_td=d['sttd'], post=True))
SPO = None   # seasons plus playoff rows, made once positions are settled
comb = []
for r in csv.DictReader(open(f'{DL}/combine.csv', encoding='utf-8')):
    pid = person('', r['pfr_id'], r['player_name']); r['pid'] = pid; comb.append(r)
FULL = {v: k for k, v in TEAM.items()}
pfr2g_early = {r['pfr_id']: g for g, r in players.items() if r.get('pfr_id')}
trades = []
TRADE_SWAP = {'1174', '1184', '1344', '1345'}   # nflverse has gave and received the wrong way round (twenty-agent audit: Kerley/Thomas, Derby, Robinson, Marcus Johnson/Daniels)
VOIDED_TRADES = {('John McCargo', '2008')}       # the Colts deal fell through on his physical and he went back to Buffalo
for r in csv.DictReader(open(f'{DL}/trades_r.csv', encoding='utf-8')):
    if r['trade_id'] in TRADE_SWAP: r['gave'], r['received'] = r['received'], r['gave']
    if (r['pfr_name'], r['season']) in VOIDED_TRADES: continue
    if r['pfr_id'] and TEAM.get(r['gave']) and not r['pick_season']:  # a traded pick isn't a traded player
        g_ = pfr2g_early.get(r['pfr_id'], '')
        ls_ = (players.get(g_, {}).get('last_season') or '').split('.')[0]
        if ls_.isdigit() and int(ls_) < int(r['season']) - 10: continue  # a coach traded long after his playing days (Sean Payton, 2023) isn't a traded player
        trades.append(dict(pid=person('', r['pfr_id'], r['pfr_name']), team=TEAM[r['gave']], y=int(r['season'])))
# trades the nflverse file doesn't have: it stops at April 17, 2026, and misses a few older deals (ten-agent audit, checked against
# each player's games for two teams in the 2026 weekly file and the 2025 and 2026 rosters)
TRADE_FIX = [('Quandre Diggs', 'DET', 2019), ('George Johnson', 'DET', 2015), ('Dexter Lawrence', 'NYG', 2026),
             ('Cam Jurgens', 'PHI', 2026), ('Marvin Harrison Jr.', 'ARI', 2026), ('Quenton Nelson', 'IND', 2026), ('DeForest Buckner', 'IND', 2026),
             ('Jeffery Simmons', 'TEN', 2026), ('Jacoby Brissett', 'ARI', 2026), ('Jessie Bates', 'ATL', 2026), ('Davon Godchaux', 'NO', 2026),
             ('Andre Cisco', 'NYJ', 2026), ('Jordan Davis', 'PHI', 2026), ('Keenan Allen', 'IND', 2026), ('Amani Hooker', 'TEN', 2026),
             ('Kirk Cousins', 'LV', 2026), ('Josh Downs', 'IND', 2026), ('Ryan Neuzil', 'ATL', 2026), ('Andrew Vorhees', 'BAL', 2026),
             ('J.J. McCarthy', 'MIN', 2026), ('Joey Porter Jr.', 'PIT', 2026),
             # twenty-agent audit: April draft through August cutdown (ESPN offseason tracker, NFL.com draft tracker, SI cutdown list; each on his new
             # team in the 2026 weekly rosters). Team given only where the trackers named who sent him; the rest count on "traded in 2026" only.
             ('Myles Garrett', 'CLE', 2026), ('Jared Verse', 'LA', 2026), ('A.J. Brown', 'PHI', 2026), ('Jonathan Greenard', 'MIN', 2026),
             ('Dee Winters', 'SF', 2026), ('Tyree Wilson', 'LV', 2026), ('Wanya Morris', None, 2026), ('Caedan Wallace', None, 2026),
             ('Daniel Faalele', None, 2026), ('Deion Jones', None, 2026), ('Zamir White', None, 2026), ('Kayshon Boutte', None, 2026),
             ('Jaylen Reed', None, 2026), ('Joshua Ezeudu', None, 2026), ('Tutu Atwell', None, 2026), ('Jarquez Hunter', None, 2026),
             ('Corey Kiner', None, 2026), ('Broderick Jones', None, 2026), ('Diego Pounds', None, 2026), ('Quinn Ewers', None, 2026),
             ('Gervon Dexter Sr.', None, 2026), ('Clark Phillips III', None, 2026), ('Kyle McCord', None, 2026), ('Kaleb Johnson', None, 2026),
             ('Hunter Long', None, 2026), ('Avery Smith', None, 2026), ('Mark Redman', None, 2026), ('Jordan Meredith', None, 2026),
             ('Nathan Thomas', None, 2026), ('Jarrett Patterson', None, 2026), ('TeRah Edwards', None, 2026), ('Walter Rouse', None, 2026),
             ('Sedrick Van Pran-Granger', None, 2026)]
_seen = {(t['pid'], t['y']) for t in trades}
for nm_, gave_, y_ in TRADE_FIX:
    g_ = None
    nm_n = norm(nm_)
    for yy, need_team in ((y_ - 1, True), (y_, True), (y_, False)):  # the team that sent him first, so a namesake can't slip in
        if need_team and not gave_: continue
        fp_ = f'{DL}/roster_{yy}.csv'
        if not os.path.exists(fp_): continue
        hits = {r['gsis_id'] for r in csv.DictReader(open(fp_, encoding='utf-8')) if norm(r['full_name']) == nm_n and r['gsis_id'] and (not need_team or r['team'] == gave_)}
        if len(hits) == 1: g_ = hits.pop(); break
        if len(hits) > 1: print('TRADE_FIX: two players named', nm_, yy); break
    if not g_: print('TRADE_FIX: no roster row for', nm_); continue
    pid_ = person(g_, players.get(g_, {}).get('pfr_id', ''), nm_)
    if (pid_, y_) in _seen: continue
    trades.append(dict(pid=pid_, team=TEAM.get(gave_) if gave_ else None, y=y_))
CUR_OVER = not any(r['season'] == str(CUR) and r['game_type'] == 'REG' and r['result'] in ('', 'NA') for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')))
_wk_cur = max([int(r['week']) for r in csv.DictReader(open(f'{DL}/weekly_all.csv', encoding='utf-8')) if r.get('season') == str(CUR) and r.get('week', '').isdigit() and r.get('season_type', 'REG') == 'REG'] or [0])
CUR_OVER = CUR_OVER and _wk_cur >= 18   # and the stats file has the last week in it
sb_win = []
for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
    if r['game_type'] == 'SB' and r['home_score'] not in ('', 'NA') and int(r['season']) >= 1999:
        w = r['home_team'] if f(r['home_score']) > f(r['away_score']) else r['away_team']
        sb_win.append((int(r['season']), TEAM.get(w)))
# global fame is worked out at the end, once every source has added its people
fame = {}
POSW = {'QB': 1.8, 'RB': 1.8, 'FB': 1.0, 'HB': 1.8, 'WR': 1.6, 'TE': 1.1, 'DE': 1.15, 'DT': 1.05, 'NT': 1.0, 'DL': 1.1, 'LB': 1.1, 'OLB': 1.1, 'ILB': 1.1, 'MLB': 1.2,
        'CB': 1.0, 'S': 1.0, 'SS': 1.0, 'FS': 1.0, 'DB': 1.0, 'K': 0.5, 'P': 0.45, 'LS': 0.2}
def prow(pid):
    if pid in players: return players[pid]
    if pid.startswith('X:'):
        k = pid[2:]
        return pfr_row.get(k) or players.get(k)
    return None
def draftw(r):
    rd, pk = (r or {}).get('draft_round', ''), (r or {}).get('draft_pick', '')
    if rd == '1': return 2.0 if pk.isdigit() and int(pk) <= 10 else 1.6
    if rd == '2': return 1.25
    return 1.0 if rd else 0.8
def pre_years(pid):
    r = prow(pid)
    if not r: return 0
    try: a, b = int(r['rookie_season']), int(r['last_season'])
    except (ValueError, KeyError): return 0
    return max(0, min(b, 1998) - a + 1)
def cav(pid):
    # career value for pre-1999 questions: Pro Football Reference's car_av where the draft file has it (1980 on), else an estimate from career length
    v = f(dp.get(pid, {}).get('car_av', ''))
    if v: return v
    r = prow(pid); n = pre_years(pid)
    return n * 5 * POSW.get((r or {}).get('position', ''), 0.8) / 1.3 * draftw(r) / 1.3 if n else 0
def qyr(pid):
    # value of one season with a team: career value spread over the career, so a star's one season counts more than a backup's ten
    r_ = dp.get(pid)
    v = f((r_ or {}).get('car_av', ''))
    if v:
        n = (int(r_['to']) - int(r_['season']) + 1) if (r_.get('to') or '').isdigit() else (max(1, pre_years(pid) or 1) if r_.get('supp') else 1)
        return v / max(1, n)
    r = prow(pid)
    return 5 * POSW.get((r or {}).get('position', ''), 0.8) / 1.3 * draftw(r) / 1.3 if r else 1
# Hall of Famers who played after 1980 but aren't in the draft file's honors (drafted before 1980, or undrafted).
# Typed from general football knowledge; it only lifts their fame so they count as common answers.
OLD_HOF = {'Joe Montana', 'Bob Griese', 'Dan Fouts', 'Terry Bradshaw', 'Ken Stabler', 'Warren Moon', 'Walter Payton', 'Tony Dorsett', 'Earl Campbell',
    'Franco Harris', 'John Riggins', 'James Lofton', 'Steve Largent', 'Charlie Joiner', 'John Stallworth', 'Lynn Swann', 'Harold Carmichael',
    'Cliff Branch', 'Drew Pearson', 'Kellen Winslow', 'Ozzie Newsome', 'Dave Casper', 'John Hannah', 'Mike Webster', 'Art Shell', 'Gene Upshaw',
    'Dan Dierdorf', 'Jackie Slater', 'Joe DeLamielleure', 'Ron Yary', 'Joe Jacoby', 'Joe Greene', 'L.C. Greenwood', 'Jack Youngblood',
    'Randy White', 'Lee Roy Selmon', 'Elvin Bethea', 'Fred Dean', 'Dan Hampton', 'Claude Humphrey', 'Joe Klecko', 'Jack Lambert', 'Jack Ham',
    'Ted Hendricks', 'Robert Brazile', 'Randy Gradishar', 'Harry Carson', 'Mel Blount', 'Mike Haynes', 'Ken Houston', 'Donnie Shell',
    'Jan Stenerud', 'Ray Guy'}
old_hof = set()
for r in players.values():
    try: ok = r['display_name'] in OLD_HOF and int(r['rookie_season']) <= 1984 and int(r['last_season']) >= 1980  # <= 1984: Warren Moon came from the CFL in 1984
    except ValueError: ok = False
    if ok: old_hof.add(r['pfr_id'] or r['gsis_id'])
def compute_fame():
    for pid, ss in seasons.items():
        v = sum(s['val'] for s in ss)
        last = max([s['y'] for s in ss] or [int(dp.get(pid, {}).get('season', 1999))])
        mult = 1.4 if last >= 2022 else 1.15 if last >= 2016 else 1.0
        r = prow(pid)
        if (r or {}).get('draft_round') == '1': mult *= 1.2
        n = pre_years(pid)  # seasons before stats begin (1999); length counts, but less than linearly, so long-time backups don't outrank stars
        pre = 250 * n ** 0.7 * POSW.get((r or {}).get('position', ''), 0.8) * draftw(r) if n else 0
        if r and (r.get('pfr_id') or r.get('gsis_id')) in old_hof: pre = pre * 2 + 4000
        fame[pid] = v * mult + pre + extra_fame.get(pid, 0) + 1
pending = []
an = lambda w: 'an' if w[:1].lower() in 'aeiou' else 'a'
KEEP0 = set()
if SCHED and os.path.exists(SCHED):
    try: KEEP0 = {re.sub(r'-(1999|1980)-on$', '', i) for k, v in json.load(open(SCHED)).items() if int(k) <= (TODAY - date(2026, 12, 21)).days + 3 for i in v}
    except Exception: pass
def add(text, kind, members, team=None, local=False, minn=20, cat='lg', subj=None):
    # members: dict pid -> question-specific value. Fewer than 10 answers makes the rarity tiers meaningless, so 10 is the floor.
    members = {p_: v_ for p_, v_ in members.items() if (names.get(p_) or '').strip()}  # an unidentified player row has no name to type
    if len(members) < max(minn, 10):  # a locked day's question stays even if a fix leaves it short (answers can be removed there, the question can't)
        qid_ = re.sub(r'-(1999|1980)-on$', '', kind + ':' + re.sub('[^a-z0-9]+', '-', text.replace('the Washington', 'Washington').lower()).strip('-')[:70])
        if qid_ not in KEEP0 or len(members) < 3: return
    pending.append((text, kind, team, local, cat, dict(members), subj))
# running backs: the stats or the roster lists RB/FB, or 20+ carries for that team (Woodhead 2009 Jets, Patterson 2018 Patriots)
ISRB = lambda s: s['pos'] in ('RB', 'FB', 'HB') or s.get('pos0') in ('RB', 'FB', 'HB') or (s.get('car', 0) >= 20 and s['pos'] in ('WR', 'TE') and s.get('pos0', s['pos']) != 'QB')
ISRBS = lambda s: s['pos'] in ('RB', 'FB', 'HB') or s.get('pos0') in ('RB', 'FB', 'HB')  # league questions: listed as a back that season (not Tyreek Hill or Deebo Samuel)
def teamq(cond, valf, text, kind, minn=20, cat='team', src=None):
    for t in sorted(set(TEAM.values())):
        m = {}
        for pid, ss in (tsplit if src is None else src).items():
            v = sum(valf(s) for s in ss if s['team'] == t and cond(s))
            if any(s['team'] == t and cond(s) for s in ss): m[pid] = max(v, 0.1)
        add(text.format(t=t), kind, m, team=t, local=(t == 'Lions'), minn=minn, cat=cat)
teamq(lambda s: s['att'] >= 1 and s['pg'] == 'QB', lambda s: s['pyd'] + 20*s['ptd'], 'Name a quarterback who threw a pass for the {t}', 'tqb', minn=15)
teamq(lambda s: s['car'] >= 1 and ISRB(s), lambda s: s['ryd'] + s['recyd'] + 20*s['rtd'], 'Name a running back who had a carry for the {t}', 'trb')
teamq(lambda s: s['rec'] >= 1 and s['pos'] == 'WR', lambda s: s['recyd'] + 20*s['rectd'], 'Name a wide receiver who caught a pass for the {t}', 'twr')
teamq(lambda s: s['rec'] >= 1 and s['pos'] == 'TE', lambda s: s['recyd'] + 20*s['rectd'], 'Name a tight end who caught a pass for the {t}', 'tte')
teamq(lambda s: s['sk'] >= 0.5, lambda s: s['sk'], 'Name a player who recorded a sack for the {t}', 'tsk')
teamq(lambda s: s['di'] >= 1, lambda s: s['di'], 'Name a player who intercepted a pass for the {t}', 'tint')
def SPOF():
    global SPO
    if SPO is None: SPO = {p_: list(seasons.get(p_, [])) + POSTX.get(p_, []) for p_ in set(seasons) | set(POSTX)}
    return SPO
def leagueq(cond, valf, text, kind, cat='lg', src=None, minn=20):
    m = {}
    for pid, ss in (seasons if src is None else src).items():
        hit = [s for s in ss if cond(s)]
        if hit: m[pid] = sum(valf(s) for s in hit)
    add(text, kind, m, cat=cat, minn=minn)
leagueq(lambda s: s['ryd'] >= 1000, lambda s: s['ryd'], 'Name a player with a 1,000-yard rushing season', 'l1kr')
leagueq(lambda s: s['recyd'] >= 1000, lambda s: s['recyd'], 'Name a player with a 1,000-yard receiving season', 'l1kw')
leagueq(lambda s: s['pyd'] >= 4000, lambda s: s['pyd'], 'Name a quarterback with a 4,000-yard passing season', 'l4kp')
leagueq(lambda s: s['ptd'] >= 30, lambda s: s['ptd'], 'Name a quarterback who threw 30+ touchdowns in a season', 'l30p')
leagueq(lambda s: s['rectd'] >= 10, lambda s: s['rectd'], 'Name a player with 10+ receiving touchdowns in a season', 'l10r')
leagueq(lambda s: s['rtd'] >= 12, lambda s: s['rtd'], 'Name a player with 12+ rushing touchdowns in a season', 'l12ru')
leagueq(lambda s: s['rec'] >= 100, lambda s: s['rec'], 'Name a player with 100+ catches in a season', 'l100c')
leagueq(lambda s: s['sk'] >= 10, lambda s: s['sk'], 'Name a player with 10+ sacks in a season', 'l10s')
leagueq(lambda s: s['di'] >= 6, lambda s: s['di'], 'Name a player with 6+ interceptions in a season', 'l6i')
leagueq(lambda s: s['fg50'] >= 1, lambda s: s['fg50'], 'Name a kicker who made a 50+ yard field goal', 'l50fg')
leagueq(lambda s: s['pos'] == 'TE' and s['recyd'] >= 800, lambda s: s['recyd'], 'Name a tight end with an 800-yard receiving season', 'lte8')
leagueq(lambda s: s['pg'] == 'QB' and s['ryd'] >= 500, lambda s: s['ryd'], 'Name a quarterback who ran for 500+ yards in a season', 'lqbr')
# return touchdowns: a special-teams touchdown by a player who returned kicks or punts that season (a blocked-kick or fumble score by a linebacker doesn't count).
# The older version counted every special-teams touchdown; it stays only where a drive that has started already holds it.
TODAY_N = (TODAY - date(2026, 12, 21)).days + 1
LOCKED = set()
if SCHED and os.path.exists(SCHED):
    try: LOCKED = {i for k, v in json.load(open(SCHED)).items() if int(k) <= TODAY_N + 2 for i in v}
    except Exception: pass
RETIRED = {'lst', 'st2'}
if any(i.startswith('lst:') for i in LOCKED): leagueq(lambda s: RETTD(s) >= 1, RETTD, 'Name a player who scored a kick or punt return touchdown', 'lst', src=SPOF())  # past days' copy, same answers as lrt
leagueq(lambda s: RETTD(s) >= 1 and (HAVE_TDK or s['ret'] >= 1), RETTD, 'Name a player who scored a kick or punt return touchdown', 'lrt', src=SPOF())
DEFG = lambda s: bool(s.get('pgs', {s['pg']}) & {'DL', 'LB', 'DB'})
ALLTD = ALLT  # returns, blocked kicks and the odd catch count: Patrick Peterson's 4 punt-return TDs
leagueq(lambda s: DEFG(s) and ALLTD(s) >= 1, ALLTD, 'Name a defender who scored a touchdown', 'ldtd', src=SPOF())
leagueq(lambda s: 'DB' in s['pgs'] and ALLTD(s) >= 1, ALLTD, 'Name a defensive back who scored a touchdown (1999 on)', 'xdbtd', src=SPOF())
leagueq(lambda s: s['pint'] >= 20, lambda s: s['pint'], 'Name a quarterback who threw 20+ interceptions in a season', 'l20i')
leagueq(lambda s: s['ff'] >= 4, lambda s: s['ff'], 'Name a player who forced 4+ fumbles in a season', 'l4ff')
leagueq(lambda s: s['fgm'] >= 30, lambda s: s['fgm'], 'Name a kicker who made 30+ field goals in a season', 'l30fg')
leagueq(lambda s: s['pg'] == 'QB' and s['rtd'] >= 1, lambda s: s['rtd'], 'Name a quarterback who ran for a touchdown', 'lqbtd', src=SPOF())
leagueq(lambda s: s['pos'] == 'WR' and s['ptd'] >= 1, lambda s: s['ptd'], 'Name a wide receiver who threw a touchdown pass', 'lwrp', src=SPOF())
leagueq(lambda s: ISRBS(s) and s['ptd'] >= 1, lambda s: s['ptd'], 'Name a running back who threw a touchdown pass', 'lrbp', src=SPOF())
leagueq(lambda s: ISRBS(s) and s['rec'] >= 60, lambda s: s['rec'], 'Name a running back with 60+ catches in a season', 'lrbc')
# dropped (twenty-agent audit): play-by-play tackles run 3-31% short of official ones, so Ray Lewis and London Fletcher missed
# leagueq(lambda s: s['tk'] >= 120, lambda s: s['tk'], 'Name a player with 120+ tackles in a season', 'ltk')
leagueq(lambda s: s['pos'] == 'TE' and s['rectd'] >= 8, lambda s: s['rectd'], 'Name a tight end with 8+ touchdown catches in a season', 'lte8td')
leagueq(lambda s: s['ryd'] >= 1500, lambda s: s['ryd'], 'Name a player with a 1,500-yard rushing season', 'l15r')
leagueq(lambda s: s['recyd'] >= 1400, lambda s: s['recyd'], 'Name a player with a 1,400-yard receiving season', 'l14w')
# ---- more league questions (Dec 23), so the league slot doesn't repeat for months ----
RBP = ('RB', 'FB', 'HB')
scrim = lambda s: s['ryd'] + s['recyd']
LQ = [
    (lambda s: s['ryd'] >= 1200, lambda s: s['ryd'], 'Name a player with a 1,200-yard rushing season', 'x12r'),
    (lambda s: s['recyd'] >= 1300, lambda s: s['recyd'], 'Name a player with a 1,300-yard receiving season', 'x13w'),
    (lambda s: s['pyd'] >= 4500, lambda s: s['pyd'], 'Name a quarterback with a 4,500-yard passing season', 'x45p'),
    (lambda s: s['pyd'] >= 5000, lambda s: s['pyd'], 'Name a quarterback with a 5,000-yard passing season', 'x50p'),
    (lambda s: s['ptd'] >= 35, lambda s: s['ptd'], 'Name a quarterback who threw 35+ touchdowns in a season', 'x35p'),
    (lambda s: s['ptd'] >= 40, lambda s: s['ptd'], 'Name a quarterback who threw 40+ touchdowns in a season', 'x40p'),
    (lambda s: s['sk'] >= 12, lambda s: s['sk'], 'Name a player with 12+ sacks in a season', 'x12s'),
    (lambda s: s['sk'] >= 15, lambda s: s['sk'], 'Name a player with 15+ sacks in a season', 'x15s'),
    (lambda s: s['di'] >= 8, lambda s: s['di'], 'Name a player with 8+ interceptions in a season', 'x8i'),
    (lambda s: s['rtd'] >= 15, lambda s: s['rtd'], 'Name a player with 15+ rushing touchdowns in a season', 'x15rt'),
    (lambda s: s['rectd'] >= 12, lambda s: s['rectd'], 'Name a player with 12+ touchdown catches in a season', 'x12wt'),
    (lambda s: s['rec'] >= 110, lambda s: s['rec'], 'Name a player with 110+ catches in a season', 'x110c'),
    (lambda s: s['rec'] >= 120, lambda s: s['rec'], 'Name a player with 120+ catches in a season', 'x120c'),
    (lambda s: scrim(s) >= 2000, scrim, 'Name a player with 2,000 scrimmage yards in a season', 'x2ks'),
    (lambda s: scrim(s) >= 1800, scrim, 'Name a player with 1,800 scrimmage yards in a season', 'x18s'),
    (lambda s: s['ryd'] >= 1000 and s['recyd'] >= 500, scrim, 'Name a player with 1,000 rushing and 500 receiving yards in one season', 'x1k5'),
    (lambda s: ISRBS(s) and s['rec'] >= 80, lambda s: s['rec'], 'Name a running back with 80+ catches in a season', 'xrb80'),
    (lambda s: ISRBS(s) and s['recyd'] >= 700, lambda s: s['recyd'], 'Name a running back with 700+ receiving yards in a season', 'xrb7w'),
    (lambda s: s['pos'] == 'WR' and s['rectd'] >= 14, lambda s: s['rectd'], 'Name a wide receiver with 14+ touchdown catches in a season', 'xwr14'),
    (lambda s: s['pos'] == 'TE' and s['recyd'] >= 900, lambda s: s['recyd'], 'Name a tight end with a 900-yard receiving season', 'xte9h'),
    (lambda s: s['pos'] == 'TE' and s['rectd'] >= 10, lambda s: s['rectd'], 'Name a tight end with 10+ touchdown catches in a season', 'xte10'),
    (lambda s: s['pos'] == 'TE' and s['rec'] >= 85, lambda s: s['rec'], 'Name a tight end with 85+ catches in a season', 'xte85'),
    (lambda s: s['pg'] == 'QB' and s['ryd'] >= 700, lambda s: s['ryd'], 'Name a quarterback who ran for 700+ yards in a season', 'xqb7r'),
    (lambda s: s['pg'] == 'QB' and s['rtd'] >= 6, lambda s: s['rtd'], 'Name a quarterback who ran for 6+ touchdowns in a season', 'xqb6t'),
    (lambda s: s['pg'] == 'QB' and s['att'] >= 300 and round(100 * s['comp'] / max(s['att'], 1), 1) >= 68.0, lambda s: s['comp'] / max(s['att'], 1), 'Name a quarterback who completed 68% of his passes in a season (300+ attempts)', 'xqbpct'),
    (lambda s: s['pg'] == 'QB' and s['pyd'] >= 4000 and s['pint'] <= 10, lambda s: s['pyd'], 'Name a quarterback with 4,000 passing yards and 10 or fewer interceptions in a season', 'xqb4k10'),
    (lambda s: s['pint'] >= 25, lambda s: s['pint'], 'Name a quarterback who threw 25+ interceptions in a season', 'xqb25i'),
# dropped (twenty-agent audit): play-by-play tackles run 3-31% short of official ones, so Ray Lewis and London Fletcher missed
# (lambda s: s['tk'] >= 140, lambda s: s['tk'], 'Name a player with 140+ tackles in a season', 'x140t'),
    (lambda s: s['pd'] >= 20, lambda s: s['pd'], 'Name a player with 20+ passes defended in a season', 'x20pd'),
    (lambda s: s['ff'] >= 5, lambda s: s['ff'], 'Name a player who forced 5+ fumbles in a season', 'x5ff'),
    (lambda s: DEFG(s) and ALLTD(s) >= 2, ALLTD, 'Name a defender who scored 2+ touchdowns in a season', 'x2dtd'),

    (lambda s: 'DL' in s['pgs'] and s['sk'] >= 10, lambda s: s['sk'], 'Name a defensive lineman with 10+ sacks in a season', 'xdl10'),
    (lambda s: 'LB' in s['pgr'] and s['sk'] >= 10, lambda s: s['sk'], 'Name a linebacker with 10+ sacks in a season', 'xlb10'),
    (lambda s: 'DB' in s['pgs'] and s['sk'] >= 3, lambda s: s['sk'], 'Name a defensive back with 3+ sacks in a season', 'xdb3s'),
    (lambda s: 'LB' in s['pgr'] and s['di'] >= 3, lambda s: s['di'], 'Name a linebacker with 3+ interceptions in a season', 'xlb3i'),
    (lambda s: s['fgm'] >= 35, lambda s: s['fgm'], 'Name a kicker who made 35+ field goals in a season', 'x35fg'),
    (lambda s: s['fglong'] >= 55, lambda s: s['fglong'], 'Name a kicker who made a 55+ yard field goal', 'x55fg'),
    (lambda s: s['fg60'] >= 1, lambda s: s['fg60'], 'Name a kicker who made a 60+ yard field goal', 'x60fg'),
    (lambda s: s['fg50'] >= 6, lambda s: s['fg50'], 'Name a kicker who made 6+ field goals of 50+ yards in a season', 'x6fg50'),
    (lambda s: s['fgm'] * 3 + s['pat'] >= 140, lambda s: s['fgm'] * 3 + s['pat'], 'Name a kicker who scored 140+ points in a season', 'xk140'),
    (lambda s: s['ptlong'] >= 70, lambda s: s['ptlong'], 'Name a punter with a 70+ yard punt', 'xp70'),
    (lambda s: s['pta'] >= 40 and s['pty'] / max(s['pta'], 1) >= 48, lambda s: s['pty'] / max(s['pta'], 1), 'Name a punter who averaged 48+ yards a punt in a season', 'xp48'),
    (lambda s: s['kry'] >= 1000, lambda s: s['kry'], 'Name a player with 1,000 kickoff return yards in a season', 'xkr1k'),
    (lambda s: s['pry'] >= 500, lambda s: s['pry'], 'Name a player with 500 punt return yards in a season', 'xpr5'),
    (lambda s: s['r40'] >= 5, lambda s: s['r40'], 'Name a player with 5+ runs of 40 yards in a season', 'xr40'),
    (lambda s: s['w40'] >= 5, lambda s: s['w40'], 'Name a player with 5+ catches of 40 yards in a season', 'xw40'),
    (lambda s: s['p40'] >= 12, lambda s: s['p40'], 'Name a quarterback with 12+ completions of 40 yards in a season', 'xp40'),
    (lambda s: s['tgt'] >= 150, lambda s: s['tgt'], 'Name a player who was targeted 150+ times in a season', 'x150tg'),
    (lambda s: s['car'] >= 300, lambda s: s['car'], 'Name a player with 300+ carries in a season', 'x300c'),
    (lambda s: s['car'] >= 350, lambda s: s['car'], 'Name a player with 350+ carries in a season', 'x350c'),
    (lambda s: s['comp'] >= 400, lambda s: s['comp'], 'Name a quarterback with 400+ completions in a season', 'x400cp'),
    (lambda s: s['att'] >= 600, lambda s: s['att'], 'Name a quarterback who threw 600+ passes in a season', 'x600a'),
    (lambda s: s['sksuf'] >= 50, lambda s: s['sksuf'], 'Name a quarterback who was sacked 50+ times in a season', 'x50sk'),
    (lambda s: ALLT(s) >= 18, ALLT, 'Name a player who scored 18+ touchdowns in a season', 'x18td'),
    (lambda s: s['ptd'] >= 30 and s['pint'] <= 10, lambda s: s['ptd'], 'Name a quarterback with 30+ touchdown passes and 10 or fewer interceptions in a season', 'xqb3010'),
    (lambda s: s['rec'] >= 100 and s['rectd'] >= 10, lambda s: s['rec'], 'Name a player with 100 catches and 10 touchdown catches in one season', 'x100c10'),
    (lambda s: s['recyd'] >= 1000 and s['rectd'] >= 10, lambda s: s['recyd'], 'Name a player with 1,000 receiving yards and 10 touchdown catches in one season', 'x1kw10'),
    (lambda s: s['ryd'] >= 1000 and s['rtd'] >= 10, lambda s: s['ryd'], 'Name a running back with 1,000 rushing yards and 10 rushing touchdowns in one season', 'x1kr10'),
    (lambda s: ISRBS(s) and ALLT(s) >= 15, ALLT, 'Name a running back who scored 15+ touchdowns in a season', 'xrb15'),
    (lambda s: s['pg'] == 'QB' and s['ryd'] >= 400 and s['ptd'] >= 25, lambda s: s['ryd'], 'Name a quarterback with 400 rushing yards and 25 touchdown passes in one season', 'xqbdual'),
    (lambda s: s['pos'] == 'WR' and s['rec'] >= 100, lambda s: s['rec'], 'Name a wide receiver with 100+ catches in a season', 'xwr100'),
    (lambda s: s['di'] >= 6 and s['dtd'] >= 1, lambda s: s['di'], 'Name a player with 6+ interceptions and a defensive touchdown in one season', 'x6idt'),
]
# the season files hold no targets for 2003-2008: the men with 150 or more, from Pro Football Reference
for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'facts', 'targets.csv'), encoding='utf-8')):
    for s in seasons.get(r['game_id'], ()):
        if s['y'] == int(r['season']): s['tgt'] = max(s['tgt'], f(r['targets']))
for c_, v_, t_, k_ in LQ: leagueq(c_, v_, t_, k_)
# careers since 1999 (season stats start in 1999, so "since 1999" says what counts)
def careerq(total, need, text, kind, cond=lambda pid, ss: True, minn=12):
    m = {}
    for pid, ss in seasons.items():
        if ss and cond(pid, ss):
            v = total(ss)
            if v >= need: m[pid] = v
    add(text, kind, m, minn=minn, cat='lg')
S_ = lambda k: (lambda ss: sum(s[k] for s in ss))
cnt = lambda pred: (lambda ss: sum(1 for s in ss if pred(s)))
careerq(S_('ryd'), 10000, 'Name a player with 10,000 rushing yards since 1999', 'k10kr')
careerq(S_('recyd'), 10000, 'Name a player with 10,000 receiving yards since 1999', 'k10kw')
careerq(S_('pyd'), 40000, 'Name a quarterback with 40,000 passing yards since 1999', 'k40kp')
careerq(S_('sk'), 100, 'Name a player with 100 sacks since 1999', 'k100s')
careerq(S_('di'), 35, 'Name a player with 35 interceptions since 1999', 'k35i', minn=10)
careerq(S_('ptd'), 250, 'Name a quarterback with 250 touchdown passes since 1999', 'k250p', minn=10)
careerq(S_('rtd'), 75, 'Name a player with 75 rushing touchdowns since 1999', 'k75rt')
careerq(S_('rectd'), 75, 'Name a player with 75 touchdown catches since 1999', 'k75wt')
careerq(S_('rec'), 800, 'Name a player with 800 catches since 1999', 'k800c')
# dropped (twenty-agent audit): play-by-play tackles run 3-31% short of official ones, so Ray Lewis and London Fletcher missed
# careerq(S_('tk'), 900, 'Name a player with 900 tackles since 1999', 'k900t')
careerq(S_('fgm'), 300, 'Name a kicker with 300 field goals since 1999', 'k300fg')
careerq(lambda ss: sum(s['ryd'] + s['recyd'] for s in ss), 13000, 'Name a player with 13,000 scrimmage yards since 1999', 'k13ks', minn=10)
careerq(S_('g'), 200, 'Name a player who played 200+ games since 1999', 'k200g')
careerq(S_('ff'), 25, 'Name a player who forced 25+ fumbles since 1999', 'k25ff')
careerq(S_('ryd'), 3000, 'Name a quarterback with 3,000 rushing yards since 1999', 'kqb3kr', cond=lambda pid, ss: ss[0]['pg'] == 'QB', minn=10)
careerq(S_('rectd'), 50, 'Name a tight end with 50 touchdown catches since 1999', 'kte50', cond=lambda pid, ss: 'TE' in pgroups(pid))
careerq(S_('recyd'), 6000, 'Name a tight end with 6,000 receiving yards since 1999', 'kte6k', cond=lambda pid, ss: 'TE' in pgroups(pid))
careerq(S_('rec'), 400, 'Name a running back with 400 catches since 1999', 'krb400', cond=lambda pid, ss: sum(1 for s in ss if ISRBS(s)) > sum(1 for s in ss if s['pos'] == 'TE'))  # not Chris Cooley
careerq(S_('dtd'), 6, 'Name a player with 6+ defensive touchdowns since 1999', 'k6dtd')
careerq(lambda ss: sum(s['sk'] for s in ss if 'LB' in s['pgr']), 50, 'Name a linebacker with 50 sacks since 1999', 'klb50')  # sacks made as a linebacker
careerq(cnt(lambda s: s['recyd'] >= 1000), 5, 'Name a player with five or more 1,000-yard receiving seasons since 1999', 'k5x1kw')
careerq(cnt(lambda s: s['ryd'] >= 1000), 5, 'Name a player with five or more 1,000-yard rushing seasons since 1999', 'k5x1kr', minn=10)
careerq(cnt(lambda s: s['pyd'] >= 4000), 4, 'Name a quarterback with four or more 4,000-yard seasons since 1999', 'k4x4kp')
careerq(cnt(lambda s: s['sk'] >= 10), 3, 'Name a player with three or more 10-sack seasons since 1999', 'k3x10s')
careerq(lambda ss: len({s['team'] for s in ss if s['recyd'] >= 1000 or s['ryd'] >= 1000}), 2, 'Name a player with a 1,000-yard season for two different teams since 1999', 'k1k2t')

# ---- draft ----
for pid, rows in dps.items():  # supplemental picks have no career value in the file: estimate it, so Steve Young doesn't rank below Art Schlichter
    for r in rows:
        if r.get('supp') and not f(r['car_av']):
            v_ = cav(pid) or sum(s_['val'] for s_ in seasons.get(pid, [])) / 40
            r['car_av'] = str(round(v_, 1))   # no honors bonus: fame already counts them, and it put Young above Montana
dval = lambda s: s['av'] + 8*s['pb'] + max(0, 40 - s['pk'])*0.5 + (20 if s['y'] >= CUR - 2 else 0) + 1
dsrc = {pid: [dict(team=fr(r['team'], int(r['season'])), y=int(r['season']), rd=int(r['round']), pk=int(r['pick']) or (40 if r.get('supp') else 0), pos=r['position'], col=r['college'],
        av=f(r['car_av']), pb=f(r['probowls']), ap=f(r['allpro'])) for r in sorted(rows, key=lambda r: int(r['season'])) if r['round'].isdigit()] for pid, rows in dps.items()}
dsrc = {k: v for k, v in dsrc.items() if v}
# Andrew's rule (Dec 24): on "the TEAM drafted who made a Pro Bowl", rarity goes by what he did for that team, so Favre for the
# Falcons, Elway for the Colts and Eli for the Chargers score as rare. The share is his career value with the team that drafted
# him (dr_av) over his whole career value (w_av), from Pro Football Reference via nflverse; blank dr_av means he never played for it.
TSHARE = {}
for pid_, rows_ in dps.items():
    for r_ in rows_:
        if not r_['round'].isdigit(): continue
        t_ = fr(r_['team'], int(r_['season'])); w_ = f(r_['w_av']); d_ = f(r_['dr_av'])
        TSHARE[(pid_, t_)] = max(TSHARE.get((pid_, t_), 0), min(1.0, d_ / max(w_, d_)) if max(w_, d_) > 0 else 1.0)
TEAMSHARE_K = ('tdpb', 'otpb', 'tdr1', 'otr1', 'tdr12000', 'tdr12010', 'tdr12020')   # Pro Bowl and first-round draft questions
teamq(lambda s: s['rd'] == 1, dval, 'Name a player the {t} drafted in the first round (1980 on)', 'tdr1', minn=15, cat='more', src=dsrc)
teamq(lambda s: s['rd'] in (2, 3), dval, 'Name a player the {t} drafted in the 2nd or 3rd round (1980 on)', 'tdr23', cat='more', src=dsrc)
leagueq(lambda s: s['pk'] == 1 and s['rd'] == 1, dval, 'Name a #1 overall draft pick (1980 on)', 'ld1', cat='more', src=dsrc)  # supplemental picks have pick 0
leagueq(lambda s: s['rd'] == 1 and s['pos'] == 'QB', dval, 'Name a quarterback drafted in the first round (1980 on)', 'ldqb', cat='more', src=dsrc)
leagueq(lambda s: s['rd'] == 1 and s['pos'] == 'WR', dval, 'Name a wide receiver drafted in the first round (1980 on)', 'ldwr', cat='more', src=dsrc)
leagueq(lambda s: s['rd'] == 1 and s['pos'] == 'RB', dval, 'Name a running back drafted in the first round (1980 on)', 'ldrb', cat='more', src=dsrc)
leagueq(lambda s: s['rd'] <= 2 and s['pos'] == 'TE', dval, 'Name a tight end drafted in the first two rounds (1980 on)', 'ldte', cat='more', src=dsrc)
leagueq(lambda s: s['rd'] >= 4 and s['pb'] >= 1, lambda s: s['pb'], 'Name a player drafted in round 4 or later who made a Pro Bowl', 'ldlate', cat='more', src=dsrc)
leagueq(lambda s: s['pb'] >= 5, lambda s: s['pb'], 'Name a player drafted since 1980 with 5+ Pro Bowls', 'ldpb5', cat='more', src=dsrc)
add('Name a Hall of Famer drafted in 1980 or later', 'hof', {pid: f(r['car_av']) + 1 for pid, r in dp.items() if r['hof'] == 'TRUE'}, minn=12, cat='more')
leagueq(lambda s: s['ap'] >= 1 and s['pos'] in ('QB','RB','WR','TE','FB'), lambda s: s['ap'], 'Name an offensive skill player drafted since 1980 who made first-team All-Pro', 'ldapo', cat='more', src=dsrc)
leagueq(lambda s: s['ap'] >= 1 and s['pos'] not in ('QB','RB','WR','TE','FB','K','P','T','G','C','OL','OT','OG'), lambda s: s['ap'], 'Name a defensive player drafted since 1980 who made first-team All-Pro', 'ldapd', cat='more', src=dsrc)
for yy in (CUR - 2, CUR - 1, CUR):
    leagueq(lambda s, yy=yy: s['y'] == yy and s['rd'] == 1, dval, f'Name a first-round pick from the {yy} draft', f'ldy{yy}', cat='now' if yy == CUR else 'more', src=dsrc)
colr1 = defaultdict(dict)
for pid, ss in dsrc.items():
    s0 = ss[0]
    if s0['rd'] == 1 and s0['col']: colr1[s0['col']][pid] = s0['av'] + 1
to_draft = lambda c: {'Miami': 'Miami (FL)', 'Miami (Ohio)': 'Miami (OH)', 'Southern California': 'USC'}.get(c, re.sub(r' State$', ' St.', c))
for pid, ss in dsrc.items():  # a first-rounder counts for every school he played at, not only the last one (Jordan Addison at Pittsburgh)
    s0 = ss[0]
    if s0['rd'] != 1: continue
    for c in colleges(pid):
        lab = to_draft(c)
        if lab in colr1 and pid not in colr1[lab]: colr1[lab][pid] = s0['av'] + 1
for c, m in colr1.items():
    cn = {'Miami (FL)': 'Miami', 'Miami (OH)': 'Miami (Ohio)'}.get(c, re.sub(r' St\.$', ' State', c))  # the same spelling as every other college question
    add(f'Name a first-round pick who played college football at {cn} (1980 on)', 'colr1', m, local=cn in ('Michigan', 'Michigan State'), cat='col')
# ---- combine ----
csrc = {}
for r in comb:
    csrc.setdefault(r['pid'], []).append(dict(fo=f(r['forty']) or 9, be=f(r['bench']), ve=f(r['vertical'])))
leagueq(lambda s: s['fo'] <= 4.35, lambda s: 5 - s['fo'], 'Name a player who ran a 4.35 or faster 40 at the combine', 'cfo', cat='more', src=csrc)
leagueq(lambda s: s['be'] >= 35, lambda s: s['be'], 'Name a player with 35+ bench press reps at the combine', 'cbe', cat='more', src=csrc)
leagueq(lambda s: s['ve'] >= 41, lambda s: s['ve'], 'Name a player with a 41-inch or higher vertical at the combine', 'cve', cat='more', src=csrc)
# ---- trades ----
tsrc = defaultdict(list)
for t in trades: tsrc[t['pid']].append(t)
teamq(lambda s: True, lambda s: 1, 'Name a player the {t} traded away', 'ttr', minn=15, cat='more', src=tsrc)
leagueq(lambda s: s['y'] == CUR, lambda s: 1, f'Name a player who was traded in {CUR}', 'ltrcur', cat='now', src=tsrc)
leagueq(lambda s: s['y'] == CUR - 1, lambda s: 1, f'Name a player who was traded in {CUR - 1}', 'ltrprev', cat='more', src=tsrc)
# ---- playoffs ----
leagueq(lambda s: s['td'] >= 1, lambda s: s['td'], 'Name a player who scored a playoff touchdown', 'ptd', cat='more', src=post)
leagueq(lambda s: s['ptd'] >= 1, lambda s: s['ptd'], 'Name a player who threw a playoff touchdown pass', 'pqb', cat='more', src=post)
leagueq(lambda s: s['sk'] >= 1, lambda s: s['sk'], 'Name a player with a playoff sack', 'psk', cat='more', src=post)
leagueq(lambda s: s['di'] >= 1, lambda s: s['di'], 'Name a player with a playoff interception', 'pint', cat='more', src=post)
teamq(lambda s: s['td'] >= 1, lambda s: s['td'], 'Name a player who scored a playoff touchdown for the {t}', 'tptd', minn=15, cat='more', src=post)
# ---- Super Bowl winners (regular-season roster of the winning team) ----
wins = defaultdict(set)
for y, t in sb_win: wins[t].add(y)
# (built after the rosters are read, so injured-reserve players like Braxton Berrios count)
# ---- this season ----
rookies = {pid for pid, r in dp.items() if r['season'] == str(CUR)} | {g for g, r in players.items() if r.get('rookie_season') == str(CUR)}
now = {pid: [s for s in ss if s['y'] == CUR] for pid, ss in seasons.items()}
now = {k: v for k, v in now.items() if v}
nowt = {pid: [s for s in ss if s['y'] == CUR] for pid, ss in tsplit.items()}  # by team: a traded player's touchdowns go to the team he scored them for
nowt = {k: v for k, v in nowt.items() if v}
teamq(lambda s: ALLT(s) >= 1, ALLT, 'Name a player who scored a touchdown for the {t} this season', 'nttd', minn=7, cat='now', src=nowt)  # 7: the Lions had 7 scorers through week 15
leagueq(lambda s: s['recyd'] >= 700, lambda s: s['recyd'], 'Name a player with 700+ receiving yards this season', 'nrec', cat='now', src=now)
leagueq(lambda s: s['ryd'] >= 600, lambda s: s['ryd'], 'Name a player with 600+ rushing yards this season', 'nrush', cat='now', src=now)
leagueq(lambda s: s['ptd'] >= 1 and s['pg'] == 'QB', lambda s: s['ptd'], 'Name a quarterback who threw a touchdown pass this season', 'nqb', cat='now', src=now)
leagueq(lambda s: s['sk'] >= 6, lambda s: s['sk'], 'Name a player with 6+ sacks this season', 'nsk', cat='now', src=now)
leagueq(lambda s: s['di'] >= 3, lambda s: s['di'], 'Name a player with 3+ interceptions this season', 'nint', cat='now', src=now)
leagueq(lambda s: s['fg50'] >= 1, lambda s: s['fg50'], 'Name a kicker who made a 50+ yard field goal this season', 'nfg', cat='now', src=now)
rk = {k: v for k, v in now.items() if k in rookies}
leagueq(lambda s: s['rtd'] + s['rectd'] + s['dtd'] + s['sttd'] + s['ptd'] >= 1, lambda s: 1 + s['rtd'] + s['rectd'] + s['ptd'], 'Name a rookie who scored or threw a touchdown this season', 'nrktd', cat='now', src=rk)
leagueq(lambda s: s['sk'] >= 1 or s['di'] >= 1, lambda s: s['sk'] + s['di'], 'Name a rookie with a sack or interception this season', 'nrkd', cat='now', src=rk)
leagueq(lambda s: s['rec'] >= 10, lambda s: s['recyd'], 'Name a rookie with 10+ catches this season', 'nrkc', cat='now', src=rk)

# ---- single games (weekly stats, 1999 to this week) ----
teamset = defaultdict(set); gfeat = defaultdict(list); tseason = defaultdict(set); spec = defaultdict(list)
gday = {}; gcoach = {}; underc = defaultdict(lambda: defaultdict(int))  # (coach, team) -> pid -> games played for that coach
COACHWK = {(r['season'], r['week'], r['team']): r['coach'] for r in csv.DictReader(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'facts', 'coach_weeks.csv'), encoding='utf-8'))}
def rcoach(r, side): return cfix(COACHWK.get((r['season'], r['week'], r[side + '_team'])) or r[side + '_coach'], r[side + '_team'])  # weeks the schedule file gives to a coach already fired (fact check, Dec 26)
def cfix(c, code):
    if c == 'Jay Rosburg': return 'Jerry Rosburg'                  # the schedule file's spelling of the 2022 Broncos interim coach
    if c == 'Jim Mora': return 'Jim Mora Sr.' if TEAM.get(code) in ('Colts', 'Saints') else 'Jim Mora Jr.'  # father (Colts) and son (Falcons, Seahawks)
    return c
for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
    for side in ('home', 'away'):
        if r[side + '_coach']: gcoach[(r['season'], r['week'], TEAM.get(r[side + '_team']))] = rcoach(r, side)
        gday[(r['season'], r['week'], TEAM.get(r[side + '_team']))] = (r['gameday'], r['weekday'], r['game_type'])  # by franchise, so STL/SD/OAK games match LA/LAC/LV stats
def special(season, week, team):
    g = gday.get((season, week, TEAM.get(team)))
    if not g: return None
    d, wd, gt = g
    if gt == 'SB': return 'sb'
    if wd == 'Thursday' and d[5:7] == '11' and 22 <= int(d[8:10]) <= 28: return 'tg'
    if d[5:10] == '12-25': return 'xmas'
    if wd == 'Monday': return 'mnf'
    return None
for r in csv.DictReader(open(f'{DL}/weekly_all.csv', encoding='utf-8')):
    if not r['player_display_name']: continue
    t = TEAM.get(r['team'] or r['recent_team'])
    if not t: continue
    pid = person(r['player_id'], '', r['player_display_name'])
    teamset[pid].add(t); tseason[(t, int(r['season']))].add(pid)
    c_ = gcoach.get((r['season'], r['week'], t))
    if c_: underc[(c_, t)][pid] += 1
    sp = special(r['season'], r['week'], r['team'] or r['recent_team'])
    if sp:
        spec[pid].append(dict(sp=sp, y=int(r['season']), td=f(r['rushing_tds']) + f(r['receiving_tds']) + f(r['def_tds']) + f(r['special_teams_tds']),
                              ptd=f(r['passing_tds']), rec=f(r['receptions']), wyd=f(r['receiving_yards']), ryd=f(r['rushing_yards']), sk=f(r['def_sacks']), di=f(r['def_interceptions'])))
    d = dict(y=int(r['season']), team=t, opp=TEAM.get(r['opponent_team']), pg=r['position_group'], pos=r['position'], post=r['season_type'] != 'REG',
             pyd=f(r['passing_yards']), ptd=f(r['passing_tds']), ryd=f(r['rushing_yards']), rtd=f(r['rushing_tds']), rec=f(r['receptions']),
             wyd=f(r['receiving_yards']), wtd=f(r['receiving_tds']), sk=f(r['def_sacks']), di=f(r['def_interceptions']), fg=f(r['fg_made']))
    d['rpos'] = rpos.get((r['player_id'], d['y'])) or d['pos']  # the weekly file repeats a player's latest position: Jordan Matthews was a receiver in 2015
    if d['pyd'] >= 250 or d['ryd'] >= 90 or d['wyd'] >= 90 or d['ptd'] >= 4 or d['rtd'] >= 2 or d['wtd'] >= 2 or d['sk'] >= 2 or d['di'] >= 2 or d['fg'] >= 4 or d['rec'] >= 10:
        gfeat[pid].append(d)
# Who counts as on a team (Andrew, Dec 23: rosters only, injured reserve included; "played for both" and jerseys need a real game).
IRC = {'R01', 'R48', 'R40', 'W03', 'R04', 'R05', 'R27'}  # injured reserve, designated to return, PUP, NFI; not retired, did-not-report or opt-out lists
res_ok = lambda r, y: r['status'] in ('RES', 'PUP') and ((r.get('status_description_abbr') or '') in IRC or (not r.get('status_description_abbr') and y < 2020)
                                                      or (y <= 2015 and (r.get('status_description_abbr') or '') in ('A01', 'I01')))  # 2002-15 reserve rows carry these codes
# whole-season injured reserve players the files leave out (verify/reserve_adds.csv: each from a season reserve list and a 0-games check)
RES_ADD = []
_raf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'reserve_adds.csv')
if os.path.exists(_raf): RES_ADD = [dict(r, season=int(r['season'])) for r in csv.DictReader(open(_raf, encoding='utf-8'))]
TSP = defaultdict(set); TSR = defaultdict(set); TSN = defaultdict(set)   # (pid) -> {(y, team)} played / reserve; (pid, y, team) -> numbers
TSG = defaultdict(set)   # game evidence only (twenty-agent audit): snaps above 0 (2012 on, playoffs too), or a 2002-12 lineman's weekly row (no stat column for them)
OLPOS = {'T', 'G', 'C', 'OL', 'OT', 'OG', 'LS'}
for fp_ in (os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'team_seasons.csv'), f'{DL}/team_seasons_cur.csv'):
    if not os.path.exists(fp_): print('no team seasons file:', fp_); continue
    cur_ = fp_.endswith('_cur.csv')
    for r in csv.DictReader(open(fp_, encoding='utf-8')):
        y_ = int(r['season'])
        if (y_ == CUR) != cur_: continue
        t_ = TEAM.get(r['team'])
        if not t_: continue
        if r['played'] == '1': TSP[r['gsis_id']].add((y_, t_))
        if 'snaps' not in r: TSG[r['gsis_id']] |= {(y_, t_)} if r['played'] == '1' else set()   # an old file: no snap column
        elif r['snaps'] == '1' or (r['played'] == '1' and y_ <= 2012 and r.get('pos', '') in OLPOS): TSG[r['gsis_id']].add((y_, t_))
        if r['reserve'] == '1': TSR[r['gsis_id']].add((y_, t_))
        for n_ in r['numbers'].split(): TSN[(r['gsis_id'], y_, t_)].add(int(n_))
# a season on injured reserve still counts as being on the team (a drafted rookie who spent his first year on IR was still a Patriot)
statyears = {pid: {s_['y'] for s_ in ss} for pid, ss in seasons.items() if ss}
onteam = defaultdict(set, {k: set(v) for k, v in teamset.items()})
ir_added = 0
for y in range(1999, CUR + 1):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        g = r['gsis_id']; t = TEAM.get(r['team'])
        if not res_ok(r, y) or not t or g not in statyears or not statyears[g] & {y - 1, y, y + 1}: continue
        if t not in onteam[g] or g not in tseason[(t, y)]: ir_added += 1
        onteam[g].add(t); tseason[(t, y)].add(g)
print('injured reserve seasons added:', ir_added)
# players on a season's active roster who never show up in the stats (offensive linemen, backup quarterbacks): they count as on that team that season
nostat = 0; stale16 = 0
for y in range(1999, CUR + 1):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        g = r['gsis_id']; t = TEAM.get(r['team'])
        if not (r['status'] in ('ACT', 'INA') or res_ok(r, y)) or not t or not g or not r['full_name']: continue
        if y == 2016 and r['status'] in ('ACT', 'INA') and (r.get('week') or '9') in ('1', '2') and (y, t) not in TSP.get(g, set()) | TSR.get(g, set()) \
           and not any(s_['y'] == y and s_['team'] == t for s_ in tsplit.get(g, [])): stale16 += 1; continue  # 2016 keeps camp rows as ACT (Vick, Colston, Reynolds)
        pid = g if seasons.get(g) else person(g, r['pfr_id'], r['full_name'])
        if pid not in tseason[(t, y)]: nostat += 1; tseason[(t, y)].add(pid)
print('rostered players with no stats added to team seasons:', nostat, '| 2016 camp rows skipped:', stale16)
def _nk(s):   # name key that also joins initials (B. J. Raji = B.J. Raji)
    out, run = [], ''
    for w in norm(s).split():
        if len(w) == 1: run += w; continue
        if run: out.append(run); run = ''
        out.append(w)
    if run: out.append(run)
    return ' '.join(out)
_rn = defaultdict(set)
for y in range(1999, CUR + 1):
    fp = f'{DL}/roster_{y}.csv'
    if os.path.exists(fp):
        for r in csv.DictReader(open(fp, encoding='utf-8')):
            if r['gsis_id']: _rn[(_nk(r['full_name']), TEAM.get(r['team']))].add(r['gsis_id'])
_pn = defaultdict(set)
for g_, r_ in players.items(): _pn[_nk(r_.get('display_name', ''))].add(g_)
res_added = 0
for r in RES_ADD:
    if r['season'] < 1999 or r['kind'] != 'roster': continue
    gs_ = _rn.get((_nk(r['name']), r['team'])) or _pn.get(_nk(r['name'])) or set()
    if len(gs_) != 1: print('reserve add: no single id for', r['name'], r['season'], r['team']); continue
    g = next(iter(gs_)); pid = g if seasons.get(g) else person(g, players.get(g, {}).get('pfr_id', ''), r['name'])
    if pid not in tseason[(r['team'], r['season'])]: tseason[(r['team'], r['season'])].add(pid); res_added += 1
print('whole-season reserve players added:', res_added)
# played a game for a team: stats, snaps (2013 on) or weekly game rosters (2002 on); 1999-2001 rosters' active players
# roster rows checked by hand (fact check, Dec 26): who really played for a club that season (1991-2012), against the roster files' status
_FCD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'facts')
FCP = {(int(r['season']), r['club'], r['game_id']): r for r in csv.DictReader(open(os.path.join(_FCD, 'played.csv'), encoding='utf-8'))}
TR = {k: r['played'] == 'yes' for k, r in FCP.items()}
PLAYED = defaultdict(set, {k: {(s_['y'], s_['team']) for s_ in ss} for k, ss in tsplit.items() if ss})
rname_ = {}
for y in range(1999, 2002):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        t = TEAM.get(r['team']); g = r['gsis_id']
        if t and g and r['status'] == 'ACT': PLAYED[g if seasons.get(g) else person(g, r['pfr_id'], r['full_name'])].add((y, t))
ts_added = 0
for g, yts in list(TSP.items()) + list(TSR.items()):
    pid = g if seasons.get(g) else person(g, players.get(g, {}).get('pfr_id', ''), players.get(g, {}).get('display_name', ''))
    if not names.get(pid): continue
    for y_, t_ in yts:
        if y_ >= CUR and y_ != CUR: continue
        if pid not in tseason[(t_, y_)]: tseason[(t_, y_)].add(pid); ts_added += 1  # cut or traded during the season after playing for them
for g, yts in TSG.items():   # a game for that team: snaps or (2002-12 linemen) a weekly row; a bare active week isn't a game (Travis Taylor, Jeff Garcia)
    pid = g if seasons.get(g) else person(g, players.get(g, {}).get('pfr_id', ''), players.get(g, {}).get('display_name', ''))
    PLAYED[pid] |= yts
for pid, ps_ in post.items():   # playoff games count as games
    for d in ps_: PLAYED[pid].add((d['y'], d['team']))
print('team seasons added from weekly rosters and snaps:', ts_added)
for (y_, t_, p_), v_ in TR.items():
    if y_ < 1999: continue
    w_ = FCP[(y_, t_, p_)]['played']   # yes: a game; no: on the roster at most; roster: on it (injured reserve) without a game; off: never on it
    if w_ == 'off': tseason[(t_, y_)].discard(p_)
    if v_ or w_ == 'roster':
        nm_ = FCP[(y_, t_, p_)]['name']
        if p_ not in names and re.fullmatch(r'\d\d-\d{7}', p_): p_ = person(p_, players.get(p_, {}).get('pfr_id', ''), nm_)
        elif p_ not in names: names[p_] = nm_; seasons.setdefault(p_, [])
        tseason[(t_, y_)].add(p_)
    if v_: PLAYED[p_].add((y_, t_))
    else: PLAYED[p_].discard((y_, t_))
for (t_, y_), ps_ in tseason.items():
    for pid in ps_: onteam[pid].add(t_)
for t, ys in wins.items():
    m = {}
    for y in ys:
        for pid in tseason.get((t, y), ()): m[pid] = sum(s['val'] for s in tsplit.get(pid, []) if s['team'] == t and s['y'] in ys) + 1
    if len(ys) >= 2: add(f'Name a player who won a Super Bowl with the {t} (1999 on)', 'sb', m, team=t, local=False, cat='more')
# colleges: every school a player went to counts, under one name
# the source is missing the Chiefs-Chargers game of Sept 17, 2000: Elvis Grbac threw 5 touchdowns and Sylvester Morris caught 3
for nm_, extra in (('Elvis Grbac', dict(ptd=5, pg='QB', pos='QB')), ('Sylvester Morris', dict(wtd=3, pg='WR', pos='WR'))):
    for pid in [p_ for p_, ss in seasons.items() if names.get(p_) == nm_ and any(s['y'] == 2000 and s['team'] == 'Chiefs' for s in ss)]:
        if any(g_['y'] == 2000 and g_['opp'] == 'Chargers' and not g_['post'] for g_ in gfeat[pid]): continue  # fix_inputs.py restored the game
        gfeat[pid].append(dict(dict(y=2000, team='Chiefs', opp='Chargers', post=False, pyd=0, ptd=0, ryd=0, rtd=0, rec=0, wyd=0, wtd=0, sk=0, di=0, fg=0), **extra))
G = lambda cond, text, kind, val=lambda s: 1, cat='feat': leagueq(cond, val, text, kind, cat=cat, src=gfeat)
G(lambda s: s['wyd'] >= 200, 'Name a player with a 200-yard receiving game', 'g200w', lambda s: s['wyd'])
G(lambda s: s['ryd'] >= 200, 'Name a player with a 200-yard rushing game', 'g200r', lambda s: s['ryd'])
G(lambda s: s['pyd'] >= 400, 'Name a quarterback with a 400-yard passing game', 'g400p', lambda s: s['pyd'])
G(lambda s: s['ptd'] >= 5, 'Name a quarterback who threw 5+ touchdowns in one game', 'g5td', lambda s: s['ptd'])
G(lambda s: s['rtd'] >= 3, 'Name a player who ran for 3+ touchdowns in one game', 'g3rtd', lambda s: s['rtd'])
G(lambda s: s['wtd'] >= 3, 'Name a player who caught 3+ touchdowns in one game', 'g3wtd', lambda s: s['wtd'])
G(lambda s: s['sk'] >= 3, 'Name a player with 3+ sacks in one game', 'g3sk', lambda s: s['sk'])
G(lambda s: s['di'] >= 2, 'Name a player with 2+ interceptions in one game', 'g2int', lambda s: s['di'])
G(lambda s: s['rec'] >= 14, 'Name a player with 14+ catches in one game', 'g14c', lambda s: s['rec'])
G(lambda s: s['fg'] >= 5, 'Name a kicker who made 5+ field goals in one game', 'g5fg', lambda s: s['fg'])
G(lambda s: s['pg'] == 'QB' and s['ryd'] >= 100, 'Name a quarterback who ran for 100+ yards in a game', 'gqbr', lambda s: s['ryd'])
G(lambda s: s.get('rpos', s['pos']) == 'TE' and s['wyd'] >= 150, 'Name a tight end with a 150-yard receiving game', 'gte150', lambda s: s['wyd'])
G(lambda s: s['post'] and s['pyd'] >= 300, 'Name a quarterback with a 300-yard passing game in the playoffs', 'gp300', lambda s: s['pyd'])
G(lambda s: s['post'] and s['ryd'] >= 100, 'Name a player with a 100-yard rushing game in the playoffs', 'gp100r', lambda s: s['ryd'])
G(lambda s: s['post'] and s['wyd'] >= 100, 'Name a player with a 100-yard receiving game in the playoffs', 'gp100w', lambda s: s['wyd'])
G(lambda s: s['y'] == CUR and not s['post'] and s['wyd'] >= 150, 'Name a player with a 150-yard receiving game this season', 'gn150w', lambda s: s['wyd'], cat='now')
G(lambda s: s['y'] == CUR and not s['post'] and s['ryd'] >= 120, 'Name a player with a 120-yard rushing game this season', 'gn120r', lambda s: s['ryd'], cat='now')
G(lambda s: s['y'] == CUR and not s['post'] and s['ptd'] >= 4, 'Name a quarterback with a 4-touchdown game this season', 'gn4td', lambda s: s['ptd'], cat='now')
teamq(lambda s: s['wyd'] >= 150, lambda s: s['wyd'], 'Name a player with a 150-yard receiving game for the {t}', 'tg150w', minn=10, src=gfeat)
teamq(lambda s: s['ryd'] >= 100, lambda s: s['ryd'], 'Name a player with a 100-yard rushing game for the {t}', 'tg100r', minn=12, src=gfeat)
teamq(lambda s: s['pyd'] >= 300, lambda s: s['pyd'], 'Name a quarterback with a 300-yard passing game for the {t}', 'tg300p', minn=12, src=gfeat)
teamq(lambda s: s['sk'] >= 2, lambda s: s['sk'], 'Name a player with a 2-sack game for the {t}', 'tg2sk', minn=15, src=gfeat)
# ---- played for both rivals ----
DIV = [['Lions','Packers','Bears','Vikings'],['Cowboys','Eagles','Giants','Washington'],['Saints','Falcons','Panthers','Buccaneers'],['49ers','Seahawks','Rams','Cardinals'],
       ['Steelers','Ravens','Browns','Bengals'],['Patriots','Jets','Bills','Dolphins'],['Colts','Titans','Jaguars','Texans'],['Chiefs','Raiders','Broncos','Chargers']]
gval = lambda pid: sum(s['val'] for s in seasons.get(pid, [])) + 1
add('Name a player who played for 6 or more teams', 'tm6', {pid: gval(pid) for pid, ts in PLAYED.items() if len({t_ for _, t_ in ts}) >= 6}, cat='feat')
# ---- careers and size ----
def career(cond, text, kind):
    m = {}
    for pid, ss in seasons.items():
        if ss and cond(pid, ss): m[pid] = gval(pid)
    add(text, kind, m, cat='feat')
yrs = lambda ss: len({s['y'] for s in ss})
career(lambda pid, ss: yrs(ss) >= 15, 'Name a player who played in 15+ seasons since 1999', 'c15')
def age_at(pid, y):
    b = players.get(pid, {}).get('birth_date') or ''
    return (y - int(b[:4])) if len(b) >= 7 and b[:4].isdigit() else None  # the age reached during that season's year (Whitworth turned 40 in Dec 2021)
career(lambda pid, ss: any((age_at(pid, s['y']) or 0) >= 40 for s in ss), 'Name a player who played in a game at age 40 or older', 'c40')
hgt = lambda pid: f(players.get(pid, {}).get('height', ''))
wgt = lambda pid: f(players.get(pid, {}).get('weight', ''))
career(lambda pid, ss: ss[0]['pg'] == 'QB' and hgt(pid) >= 77, 'Name a quarterback listed at 6\'5" or taller', 'sqb')
def mainpos(pid, ss):  # the position he played most seasons, then players.csv (Danny Woodhead is a running back)
    c = Counter(s_['pos'] for s_ in ss); top = max(c.values())
    tied = [p_ for p_, n_ in c.items() if n_ == top]
    pp = players.get(pid, {}).get('position', '')
    return pp if pp in tied else tied[0]
career(lambda pid, ss: mainpos(pid, ss) == 'WR' and 0 < hgt(pid) <= 69, 'Name a wide receiver listed at 5\'9" or shorter', 'swr')
career(lambda pid, ss: mainpos(pid, ss) in ('RB','HB','FB') and 0 < hgt(pid) <= 68, 'Name a running back listed at 5\'8" or shorter', 'srb')
career(lambda pid, ss: mainpos(pid, ss) == 'TE' and hgt(pid) >= 79, 'Name a tight end listed at 6\'7" or taller', 'ste')
career(lambda pid, ss: wgt(pid) >= 340, 'Name a player listed at 340 pounds or more', 's340')
# ---- more draft ----
teamq(lambda s: s['pb'] >= 1, lambda s: s['pb'], 'Name a player the {t} drafted who made a Pro Bowl (1980 on)', 'tdpb', minn=12, cat='more', src=dsrc)
# ---- head coaches (from the game schedules) ----
cg = defaultdict(lambda: defaultdict(int)); sbc = set()
for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
    if int(r['season']) < 1999 or r['home_score'] in ('', 'NA'): continue
    for side in ('home', 'away'):
        t = TEAM.get(r[side + '_team']); c = rcoach(r, side)
        if t and c: cg[c][t] += 1
    if r['game_type'] == 'SB':
        w = 'home' if f(r['home_score']) > f(r['away_score']) else 'away'; sbc.add(rcoach(r, w))
cid = {}
for c, tg in cg.items():
    key = 'C:' + c; names[key] = c; seasons.setdefault(key, []); extra_fame[key] += sum(tg.values()) * 12; cid[c] = key
add('Name a head coach who won a Super Bowl (1999 on)', 'hcsb', {cid[c]: sum(cg[c].values()) for c in sbc if c in cid}, minn=12, cat='more')
add('Name a head coach with 100+ games since 1999', 'hc100', {cid[c]: sum(tg.values()) for c, tg in cg.items() if sum(tg.values()) >= 100}, cat='more')
add('Name a head coach who coached 3+ different teams (1999 on)', 'hc3', {cid[c]: sum(tg.values()) for c, tg in cg.items() if len(tg) >= 3}, minn=12, cat='more')
for t in sorted(set(TEAM.values())):
    m = {cid[c]: tg[t] for c, tg in cg.items() if t in tg}
    add(f'Name a head coach of the {t} (1999 on)', 'thc', m, team=t, local=(t == 'Lions'), minn=10 if t != 'Lions' else 8, cat='more')
# ---- contracts (Over The Cap, via nflverse) ----
# contracts.csv is made from nflverse's contracts parquet by refresh.sh (needs pyarrow once; the CSV is kept between runs)
CT = []
if os.path.exists(f'{DL}/contracts.csv'):
    for r in csv.DictReader(open(f'{DL}/contracts.csv', encoding='utf-8')):
        r['year_signed'] = int(r['year_signed']) if r['year_signed'].isdigit() else 0; CT.append(r)
else:
    print('contracts skipped: no contracts.csv')
TN = {'Commanders': 'Washington', 'Redskins': 'Washington', 'Football Team': 'Washington'}
byname_ = defaultdict(set)
for g_, r_ in players.items():
    if r_.get('display_name'): byname_[norm(r_['display_name'])].add(g_)
def cperson(r):
    if r['gsis_id']: return person(r['gsis_id'], '', r['player'])
    hit = byname_.get(norm(r['player']), set())
    if len(hit) == 1:
        g_ = next(iter(hit)); return person(g_, players[g_].get('pfr_id', ''), r['player'])
    return person('', '', r['player'])
csrc2 = defaultdict(list)
for r in CT:
    if not r['player'] or not r['year_signed']: continue
    pid = cperson(r)
    t = TN.get(r['team'], r['team'])
    csrc2[pid].append(dict(pos=r['position'], team=t if t in set(TEAM.values()) else '', y=int(r['year_signed']), v=f(r['value']), apy=f(r['apy'])))
    extra_fame[pid] += min(f(r['apy']), 60) * 3
DEFP = ('ED', 'IDL', 'LB', 'CB', 'S')
M = lambda cond, text, kind, cat='more': leagueq(cond, lambda s: s['apy'] + 1, text, kind, cat=cat, src=csrc2)
M(lambda s: s['v'] >= 100, 'Name a player who signed a contract worth $100 million or more', 'm100')
M(lambda s: s['pos'] == 'QB' and s['apy'] >= 40, 'Name a quarterback who signed a deal worth $40 million or more a year', 'mqb40')
M(lambda s: s['pos'] == 'WR' and s['apy'] >= 20, 'Name a wide receiver who signed a deal worth $20 million or more a year', 'mwr20')
M(lambda s: s['pos'] in DEFP and s['apy'] >= 20, 'Name a defensive player who signed a deal worth $20 million or more a year', 'md20')
M(lambda s: s['pos'] in ('RB', 'TE') and s['apy'] >= 12, 'Name a running back or tight end who signed a deal worth $12 million or more a year', 'mrbte')
M(lambda s: s['pos'] in ('K', 'P') and s['apy'] >= 4, 'Name a kicker or punter who signed a deal worth $4 million or more a year', 'mkp')
M(lambda s: s['pos'] in ('LT','RT','LG','RG','C') and s['apy'] >= 20, 'Name an offensive lineman who signed a deal worth $20 million or more a year', 'mol')
M(lambda s: s['y'] == CUR and s['apy'] >= 10, f'Name a player who signed a deal worth $10 million or more a year in {CUR}', 'mcur', cat='now')
M(lambda s: s['y'] == CUR - 1 and s['apy'] >= 15, f'Name a player who signed a deal worth $15 million or more a year in {CUR - 1}', 'mprev')
teamq(lambda s: s['apy'] >= 10, lambda s: s['apy'], 'Name a player the {t} signed to a deal worth $10 million or more a year', 'tm10', minn=12, cat='more', src=csrc2)

# ================= era questions: decades and pre-1999 history =================
DEC = [(1999, 2009, 'from 1999 to 2009'), (2010, 2019, 'from 2010 to 2019')]
for y0, y1, lab in DEC:
    tag = f'{y0}'
    inn = lambda s, y0=y0, y1=y1: y0 <= s['y'] <= y1
    teamq(lambda s, inn=inn: inn(s) and s['car'] >= 1 and ISRB(s), lambda s: s['ryd'] + s['recyd'] + 20*s['rtd'], 'Name a running back who had a carry for the {t} ' + lab, 'erb' + tag, minn=15, cat='era')
    teamq(lambda s, inn=inn: inn(s) and s['rec'] >= 1 and s['pos'] == 'WR', lambda s: s['recyd'] + 20*s['rectd'], 'Name a wide receiver who caught a pass for the {t} ' + lab, 'ewr' + tag, minn=15, cat='era')
    teamq(lambda s, inn=inn: inn(s) and s['rec'] >= 1 and s['pos'] == 'TE', lambda s: s['recyd'] + 20*s['rectd'], 'Name a tight end who caught a pass for the {t} ' + lab, 'ete' + tag, minn=12, cat='era')
    teamq(lambda s, inn=inn: inn(s) and s['sk'] >= 0.5, lambda s: s['sk'], 'Name a player who recorded a sack for the {t} ' + lab, 'esk' + tag, minn=15, cat='era')
    teamq(lambda s, inn=inn: inn(s) and s['di'] >= 1, lambda s: s['di'], 'Name a player who intercepted a pass for the {t} ' + lab, 'eint' + tag, minn=15, cat='era')
    teamq(lambda s, inn=inn: inn(s) and s['att'] >= 1 and s['pg'] == 'QB', lambda s: s['pyd'] + 20*s['ptd'], 'Name a quarterback who threw a pass for the {t} ' + lab, 'eqb' + tag, minn=10, cat='era')
    E = lambda cond, val, text, kind: leagueq(lambda s, cond=cond, inn=inn: inn(s) and cond(s), val, text + ' ' + lab, kind + tag, cat='era')
    E(lambda s: s['ryd'] >= 1000, lambda s: s['ryd'], 'Name a player with a 1,000-yard rushing season', 'e1kr')
    E(lambda s: s['recyd'] >= 1000, lambda s: s['recyd'], 'Name a player with a 1,000-yard receiving season', 'e1kw')
    E(lambda s: s['pyd'] >= 3500, lambda s: s['pyd'], 'Name a quarterback with a 3,500-yard passing season', 'e35p')
    E(lambda s: s['sk'] >= 10, lambda s: s['sk'], 'Name a player with 10+ sacks in a season', 'e10s')
    E(lambda s: s['di'] >= 5, lambda s: s['di'], 'Name a player with 5+ interceptions in a season', 'e5i')
    E(lambda s: s['rectd'] >= 8, lambda s: s['rectd'], 'Name a player with 8+ touchdown catches in a season', 'e8r')
# pre-1999: drafted players with their career numbers (draft data runs from 1980)
old = {pid: ss for pid, ss in dsrc.items() if ss[0]['y'] <= 1998}
oldr = {pid: dp[pid] for pid in old}
O = lambda cond, val, text, kind: add(text, kind, {pid: val(oldr[pid]) + 1 for pid in old if cond(oldr[pid], old[pid][0])}, cat='era')
for y0, y1, lab in [(1980, 1989, 'in the 1980s'), (1990, 1998, 'from 1990 to 1998')]:
    w = lambda d, y0=y0, y1=y1: y0 <= d['y'] <= y1
    O(lambda r, d, w=w: w(d) and f(r['probowls']) >= 1, lambda r: f(r['probowls']) * 5 + f(r['car_av']), f'Name a player drafted {lab} who made a Pro Bowl', f'opb{y0}')
    O(lambda r, d, w=w: w(d) and r['hof'] == 'TRUE', lambda r: f(r['car_av']), f'Name a Hall of Famer drafted {lab}', f'ohof{y0}')
    O(lambda r, d, w=w: w(d) and f(r['allpro']) >= 1, lambda r: f(r['allpro']) * 5 + f(r['car_av']), f'Name a first-team All-Pro drafted {lab}', f'oap{y0}')
    O(lambda r, d, w=w: w(d) and d['rd'] == 1 and d['pos'] == 'QB', lambda r: f(r['pass_yards']) / 100, f'Name a quarterback drafted in the first round {lab}', f'oqb{y0}')
    O(lambda r, d, w=w: w(d) and f(r['rush_yards']) >= 4000, lambda r: f(r['rush_yards']) / 100, f'Name a player drafted {lab} who ran for 4,000+ career yards', f'oru{y0}')
    O(lambda r, d, w=w: w(d) and f(r['rec_yards']) >= 5000, lambda r: f(r['rec_yards']) / 100, f'Name a player drafted {lab} with 5,000+ career receiving yards', f'orec{y0}')
    O(lambda r, d, w=w: w(d) and f(r['def_sacks']) >= 50, lambda r: f(r['def_sacks']), f'Name a player drafted {lab} with 50+ career sacks', f'osk{y0}')
    O(lambda r, d, w=w: w(d) and f(r['def_ints']) >= 25, lambda r: f(r['def_ints']), f'Name a player drafted {lab} with 25+ career interceptions', f'oint{y0}')
    O(lambda r, d, w=w: w(d) and f(r['pass_tds']) >= 100, lambda r: f(r['pass_tds']), f'Name a quarterback drafted {lab} with 100+ career touchdown passes', f'optd{y0}')
O(lambda r, d: d['pk'] == 1 and d['rd'] == 1, lambda r: f(r['car_av']), 'Name a #1 overall pick from 1980 to 1998', 'o1')
for t in sorted(set(TEAM.values())):
    lab = 'Oilers' if t == 'Titans' else t
    m = {pid: f(oldr[pid]['car_av']) + 1 for pid in old if any(d['team'] == t and d['rd'] == 1 and d['y'] <= 1998 for d in old[pid])}
    add(f'Name a player the {lab} drafted in the first round from 1980 to 1998', 'otr1', m, team=t, local=(t == 'Lions'), minn=12, cat='era')
    m = {pid: f(oldr[pid]['probowls']) * 5 + f(oldr[pid]['car_av']) + 1 for pid in old if any(d['team'] == t and d['y'] <= 1998 for d in old[pid]) and f(oldr[pid]['probowls']) >= 1}
    add(f'Name a player the {lab} drafted from 1980 to 1998 who made a Pro Bowl', 'otpb', m, team=t, local=(t == 'Lions'), minn=10, cat='era')
# pre-1999 team rosters (nflverse rosters run back much further; 1980s and 1990s here)
oname = defaultdict(list)
for pid, r in oldr.items(): oname[norm(r['pfr_player_name'])].append(pid)
# old rosters carry no ids: match each row to players.csv by name + birth date, so namesakes stay apart
bdidx = defaultdict(list)
for r in players.values():
    if r.get('birth_date'): bdidx[(norm(r['display_name']), r['birth_date'])].append(r)
def old_pid(r, nm):
    g = r['gsis_id']
    if g and g in seasons and seasons[g]: return g
    if g and g in players: return person(g, players[g].get('pfr_id', ''), nm)  # Phil Simms' 1987 row has an odd birth date, but its id is right
    hit = bdidx.get((norm(nm), r.get('birth_date', '')), [])
    if len(hit) == 1: return person(hit[0]['gsis_id'], hit[0]['pfr_id'], nm)
    if len(oname.get(norm(nm), [])) == 1: return oname[norm(nm)][0]
    key = 'X:' + nm + '|' + r.get('birth_date', '')
    if key not in names: names[key] = nm; seasons.setdefault(key, [])
    return key
OLD_DROP = {'CUT', 'TRC', 'TRT', 'RET', 'NWT', 'SUS', 'EXE'}   # 1991-98: camp cuts, waivers, retired, suspended: no sign he played for them that year
OLD_DROP_80 = {'RET', 'NWT', 'EXE'}   # 1980-90 rosters list only men who played, so a traded or cut row there still played (20 of 20 checked; Culp, Dickerson's era)
OLD_NEVER = {(1983, 'Bills', 'Dave Young'), (1993, 'Lions', 'James Jones'), (1993, 'Lions', 'Bernard Wilson'), (1995, 'Lions', 'Keshon Johnson'),
             (1994, 'Chargers', 'James Fuller'), (1996, 'Bears', 'David Webb'), (1995, 'Cowboys', 'John Davis'), (1997, 'Packers', 'Ron Davis'),
             (1991, 'Vikings', 'Matt Vanderbeek')}   # dropped rows the audit found never played
OLD_PLAYED = set(); OLD_PLAYED_ANY = set()   # 1991-98 dropped rows with games found (verify/old_played.csv)
_opf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'old_played.csv')
if os.path.exists(_opf):
    for r in csv.DictReader(open(_opf, encoding='utf-8')):
        if r['season'].isdigit(): OLD_PLAYED.add((int(r['season']), r['team'], r['name']))
        else: OLD_PLAYED_ANY.add((r['team'], r['name']))
def old_keep(r, y, t, nm):
    st = r.get('status', '')
    if 'gsis_id' in r and FCP.get((y, t, old_pid(r, nm)), {}).get('played') == 'off': return False   # never on the roster
    if y >= 1991 and 'gsis_id' in r and TR.get((y, t, old_pid(r, nm))): return True
    if (y, t, nm) in OLD_NEVER: return False
    if (y, t, nm) in OLD_PLAYED or ((t, nm) in OLD_PLAYED_ANY and y >= 1990): return True
    return st not in (OLD_DROP_80 if y <= 1990 else OLD_DROP)
OLD_NOGAME = {'RES', 'INA', 'PUP', 'NFI'}                       # on the roster, but not a game
ros = defaultdict(lambda: defaultdict(set))  # (team, decade) -> pid -> seasons
ros_pl = defaultdict(set)                    # pid -> teams he played for, 1980-98
for y in range(1980, 1999):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        t = fr(r['team'], y); nm = r['full_name']
        if not t or not nm or not old_keep(r, y, t, nm): continue
        pid = old_pid(r, nm)
        ros[(t, 1980 if y <= 1989 else 1990)][pid].add(y)
        if TR.get((y, t, pid), r.get('status', '') not in OLD_NOGAME): ros_pl[pid].add(t)
sq = lambda n: norm(n).replace(' ', '')
def res_pid(r):   # a reserve row's man: the club's own man of that name first, then the one it drafted, then by name
    own = {p for d_ in (1980, 1990) for p in ros[(r['team'], d_)] if sq(names.get(p, '')) == sq(r['name'])}
    if len(own) != 1: own = {p for n_, L_ in oname.items() if n_.replace(' ', '') == sq(r['name']) for p in L_ if 0 <= r['season'] - int(oldr[p]['season']) <= 1 and fr(oldr[p]['team'], int(oldr[p]['season'])) == r['team']}
    if len(own) != 1: own = {p for (t_, d_), m_ in list(ros.items()) for p in m_ if sq(names.get(p, '')) == sq(r['name'])}
    return own.pop() if len(own) == 1 else old_pid({'gsis_id': '', 'birth_date': ''}, r['name'])
for r in RES_ADD:   # 1980-98 whole-season reserve players (roster questions only, not played-for-both)
    if r['season'] < 1999: ros[(r['team'], 1980 if r['season'] <= 1989 else 1990)][res_pid(r)].add(r['season'])
# played for both rivals, 1980 on: 1980-98 rosters plus 1999-on games and injured reserve
allteam = defaultdict(set, {k: {t_ for _, t_ in v} for k, v in PLAYED.items()})
for pid, ts in ros_pl.items(): allteam[pid] |= ts
rval = lambda pid: gval(pid) + 10 * cav(pid)
for div in DIV:
    for i in range(4):
        for j in range(i + 1, 4):
            a_, b_ = div[i], div[j]
            m = {pid: rval(pid) for pid, ts in allteam.items() if a_ in ts and b_ in ts}
            add(f'Name a player who played for both the {a_} and the {b_}', 'riv', m, local=('Lions' in (a_, b_)), minn=15, cat='more')
for (t, dcd), m in sorted(ros.items()):
    lab = 'Oilers' if t == 'Titans' else t
    when = 'in the 1980s' if dcd == 1980 else 'from 1990 to 1998'
    add(f'Name {an(lab)} {lab} player {when}', 'oros', {pid: len(ys) * qyr(pid) + 1 for pid, ys in m.items()}, team=t, local=(t == 'Lions'), minn=40, cat='era')
# ---- checked 1980-1998 lists (verify/pre1999: each fact agrees across two free sources) ----
PRE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'pre1999')
if os.path.isdir(PRE):
    rd_ = lambda fn: list(csv.DictReader(open(os.path.join(PRE, fn), encoding='utf-8')))
    opid = lambda g, bd, nm: old_pid({'gsis_id': g or '', 'birth_date': bd or ''}, nm)
    # Super Bowl winners: anyone who played a game for the winner that season, plus season-roster and injured-reserve players (same rule as 1999 on)
    sbw = defaultdict(lambda: defaultdict(float)); sball = defaultdict(float)
    for r in rd_('super_bowl_winning_rosters_1980_1998.csv'):
        pid = opid(r['gsis_id'], r['birth_date'], r['player'])
        v = rval(pid) + 1 + f(r['games_statscrew'])
        sbw[r['super_bowl_team']][pid] += v; sball[pid] += v
    for r in RES_ADD:   # whole-season injured reserve on a champion (Jeff Fisher, 1985 Bears)
        if r['kind'] == 'superbowl':
            pid = old_pid({'gsis_id': '', 'birth_date': ''}, r['name']); v = rval(pid) + 1
            if pid not in sbw[r['team']]: sbw[r['team']][pid] += v; sball[pid] += v
    for t, m in sorted(sbw.items()):
        add(f'Name a player who won a Super Bowl with the {t} from 1980 to 1998', 'osb', dict(m), team=t, local=False, minn=30, cat='era')
    add('Name a player on a Super Bowl-winning team from 1980 to 1998', 'osball', dict(sball), cat='era')
    sbq = defaultdict(float); mvp = defaultdict(float); sbc_ = defaultdict(float)
    for r in rd_('super_bowls_1980_1998.csv'):
        for side, w in (('winning', 2), ('losing', 1)):
            pid = opid(r[side + '_qb_gsis_id'], r[side + '_qb_birth_date'], r[side + '_qb_roster_name']); sbq[pid] += rval(pid) + w
        pid = opid(r['mvp_gsis_id'], r['mvp_birth_date'], r['mvp_roster_name']); mvp[pid] += rval(pid) + 1
        c = r['winning_coach']
        if c not in cid:
            key = 'C:' + c; names[key] = c; seasons.setdefault(key, []); extra_fame[key] += 150; cid[c] = key
        sbc_[cid[c]] += 1
    add('Name a quarterback who started a Super Bowl from 1980 to 1998', 'osbqb', dict(sbq), minn=15, cat='era')
    add('Name a Super Bowl MVP from 1980 to 1998', 'osbmvp', dict(mvp), minn=12, cat='era')
    add('Name a head coach who won a Super Bowl from 1980 to 1998', 'osbhc', dict(sbc_), minn=10, cat='era')
    led = defaultdict(lambda: defaultdict(float))
    for r in rd_('leaders_1980_1998.csv'):
        pid = opid(r['gsis_id'], r['birth_date'], r['roster_name']); led[r['stat']][pid] += f(r['value']) + rval(pid)
    for st, lab in (('rushing_yards', 'rushing yards'), ('receiving_yards', 'receiving yards'), ('interceptions', 'interceptions')):
        add(f'Name a player who led the NFL in {lab} in a season from 1980 to 1998', 'olead', dict(led[st]), minn=10, cat='era')
    add('Name a player who led the NFL in sacks in a season from 1982 to 1998', 'olead', dict(led['sacks']), minn=10, cat='era')
    p4 = defaultdict(float)
    for r in rd_('passing_4000_1980_1998.csv'):
        pid = opid(r['gsis_id'], r['birth_date'], r['roster_name']); p4[pid] += f(r['passing_yards'])
    add('Name a quarterback with a 4,000-yard passing season from 1980 to 1998', 'op4k', dict(p4), minn=15, cat='era')

# ---- AP awards 1980-2025 (verify/awards: every winner agrees across two free sources; 1986 DROY is Leslie O'Neal only) ----
AWD = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'awards', 'ap_awards_1980_2025.csv')
if not os.path.exists(AWD): print('STOP: awards file missing:', AWD); sys.exit(5)
if os.path.exists(AWD):
    aw = defaultdict(lambda: defaultdict(float)); AWROWS = {}
    for r in csv.DictReader(open(AWD, encoding='utf-8')):
        if r['award_code'] == 'droy' and r['season'] == '1986' and 'Offerdahl' in r['player']: continue  # Andrew checked: O'Neal won the AP award, Offerdahl was runner-up
        g = r['gsis_id']
        pid = g if g and g in seasons and seasons[g] else old_pid({'gsis_id': g or '', 'birth_date': r['birth_date'] or ''}, r['roster_name'] or r['player'])
        aw[r['award_code']][pid] += 1; AWROWS.setdefault((r['award_code'], pid), []).append(r)
    for code, lab in (('mvp', 'Name a player who won AP MVP (1980 on)'), ('opoy', 'Name an AP Offensive Player of the Year (1980 on)'),
                      ('dpoy', 'Name an AP Defensive Player of the Year (1980 on)'), ('oroy', 'Name an AP Offensive Rookie of the Year (1980 on)'),
                      ('droy', 'Name an AP Defensive Rookie of the Year (1980 on)')):
        m = aw.get(code, {})
        add(lab, 'awd', {pid: 100 * n + 3 * max(cav(pid), sum(s_['val'] for s_ in seasons.get(pid, [])) / 40, UND_CAV.get(pid, 0)) + (150 if any(int(r_['season']) >= CUR - 2 for r_ in AWROWS.get((code, pid), [])) else 0) for pid, n in m.items()}, minn=20, cat='more')

# ================= more all-era questions =================
# jersey numbers (season rosters 1999 on, players who appeared in a game)
jer = defaultdict(set)
JPOS = {'CB': 'DB', 'S': 'DB', 'SS': 'DB', 'FS': 'DB', 'DE': 'DL', 'DT': 'DL', 'NT': 'DL', 'OLB': 'LB', 'ILB': 'LB', 'MLB': 'LB', 'PK': 'K'}
for y in range(1999, CUR + 1):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        g = r['gsis_id']; num = (r['jersey_number'] or '').replace('.0', '')
        pos_ = JPOS.get(r['position'], r['position'])  # 2002-2015 rosters list CB, SS, DE, OLB and so on
        if pos_ == 'SPEC' and players.get(g, {}).get('position') in ('K', 'P'): pos_ = players[g]['position']  # 1999-2001 rosters code kickers as SPEC
        t_ = fr(r['team'], y)
        if g in seasons and seasons[g] and num.isdigit() and (y, t_) in PLAYED.get(g, ()): jer[g].add((int(num), pos_, t_))
        for n_ in TSN.get((g, y, t_), ()):
            if g in seasons and seasons[g] and (y, t_) in PLAYED.get(g, ()): jer[g].add((n_, pos_, t_))
for (g, y, t_), ns in TSN.items():  # a Lions number worn by someone who finished the year elsewhere (Bruce Irvin, 2023)
    if g in seasons and seasons[g] and (y, t_) in PLAYED.get(g, ()):
        pos_ = JPOS.get(players.get(g, {}).get('position', ''), players.get(g, {}).get('position', ''))
        for n_ in ns:
            if not any(j[0] == n_ and j[2] == t_ for j in jer[g]): jer[g].add((n_, pos_, t_))
POSN = {'QB': 'quarterback', 'RB': 'running back', 'WR': 'wide receiver', 'TE': 'tight end', 'LB': 'linebacker', 'DL': 'defensive lineman', 'DB': 'defensive back', 'K': 'kicker'}
NUMQ = [('QB', 12), ('QB', 7), ('QB', 9), ('QB', 10), ('QB', 1), ('QB', 4), ('QB', 3), ('RB', 28), ('RB', 22), ('RB', 26), ('RB', 32), ('RB', 21), ('WR', 81), ('WR', 80), ('WR', 84), ('WR', 11), ('WR', 13), ('WR', 17), ('WR', 88),
        ('TE', 87), ('TE', 88), ('TE', 85), ('TE', 89), ('LB', 52), ('LB', 54), ('LB', 55), ('LB', 56), ('LB', 50), ('DL', 99), ('DL', 91), ('DL', 94), ('DL', 92), ('DL', 93), ('DL', 90), ('DB', 21), ('DB', 24), ('DB', 23), ('DB', 20), ('DB', 43), ('DB', 31), ('K', 3), ('K', 4)]
for pos, n in NUMQ:
    add(f'Name a {POSN[pos]} who wore #{n} (1999 on)', 'jn', {pid: gval(pid) for pid, js in jer.items() if any(j[0] == n and j[1] == pos for j in js)}, cat='feat')
for lo, lab in [(80, '80s'), (90, '90s'), (20, '20s'), (50, '50s'), (10, 'teens')]:
    add(f'Name a Lions player who wore a number in the {lab} (1999 on)', 'jl', {pid: gval(pid) for pid, js in jer.items() if any(lo <= j[0] <= lo + 9 and j[2] == 'Lions' for j in js)}, team='Lions', local=True, minn=20, cat='team')
# team season leaders (1999 on)
lead = defaultdict(lambda: defaultdict(float))  # (team, stat) -> pid -> times led
by = defaultdict(list)
for pid, ss in tsplit.items():
    for x in ss: by[(x['team'], x['y'])].append((pid, x))
for (t, y), rows in by.items():
    if y == CUR and not CUR_OVER: continue  # the season isn't over (counts once every regular-season game has a result)
    for st in ('ryd', 'recyd', 'sk', 'pyd'):
        best = max((x[st] for _, x in rows), default=0)
        if best > 0:
            for pid, x in rows:
                if x[st] == best: lead[(t, st)][pid] += 1
SL = {'ryd': ('rushing yards', 'lrush'), 'recyd': ('receiving yards', 'lrec'), 'sk': ('sacks', 'lsk'), 'pyd': ('passing yards', 'lpass')}
for (t, st), m in sorted(lead.items()):
    add(f'Name a player who led the {t} in {SL[st][0]} in a season (1999 on)', 'tl' + SL[st][1], {pid: v * 10 + gval(pid) / 100 for pid, v in m.items()}, team=t, local=(t == 'Lions'), minn=8, cat='team')
# league leaders by season
ly = defaultdict(list)
for pid, ss in seasons.items():
    for x in ss: ly[x['y']].append((pid, x))
LL = {'ryd': 'rushing yards', 'recyd': 'receiving yards', 'pyd': 'passing yards', 'sk': 'sacks', 'di': 'interceptions', 'rtd': 'rushing touchdowns', 'rectd': 'touchdown catches', 'rec': 'catches'}
for st, lab in LL.items():
    m = defaultdict(float)
    for y, rows in ly.items():
        if y == CUR and not CUR_OVER: continue  # the season isn't over (counts once every regular-season game has a result)
        best = max(x[st] for _, x in rows)
        for pid, x in rows:
            if x[st] == best and best > 0: m[pid] += 1
    add(f'Name a player who led the league in {lab} for a season (1999 on)', 'll' + st, dict(m), minn=12, cat='lg')
# rookie seasons
rk_year = {g: int(r['rookie_season']) for g, r in players.items() if (r.get('rookie_season') or '').isdigit()}
R_ = lambda cond, val, text, kind: leagueq(lambda s, cond=cond: s.get('rk') and cond(s), val, text, kind, cat='lg', src={pid: [dict(x, rk=(x['y'] == rk_year.get(pid))) for x in ss] for pid, ss in seasons.items() if pid in rk_year})
R_(lambda s: s['ryd'] >= 1000, lambda s: s['ryd'], 'Name a player who ran for 1,000+ yards as a rookie', 'rk1kr')
R_(lambda s: s['recyd'] >= 1000, lambda s: s['recyd'], 'Name a player with 1,000+ receiving yards as a rookie', 'rk1kw')
R_(lambda s: s['ptd'] >= 18, lambda s: s['ptd'], 'Name a rookie quarterback who threw 18+ touchdowns', 'rkqb')
R_(lambda s: s['sk'] >= 7, lambda s: s['sk'], 'Name a rookie with 7+ sacks', 'rksk')
R_(lambda s: ALLT(s) >= 9, ALLT, 'Name a rookie who scored 9+ touchdowns', 'rktd')
if any(i.startswith('st2:') for i in LOCKED): leagueq(lambda s: s['sttd'] >= 2, lambda s: s['sttd'], 'Name a player with 2+ kick or punt return touchdowns in one season', 'st2', cat='lg')
leagueq(lambda s: RETTD(s) >= 2 and (HAVE_TDK or s['ret'] >= 1), RETTD, 'Name a player with 2+ kick or punt return touchdowns in one season', 'st2r', cat='lg')
# big games against each team
for t in sorted(set(TEAM.values())):
    m = {pid: sum(x['wyd'] for x in gs if x['opp'] == t and x['wyd'] >= 100) for pid, gs in gfeat.items() if any(x['opp'] == t and x['wyd'] >= 100 for x in gs)}
    add(f'Name a player with a 100-yard receiving game against the {t}', 'vs100w', m, team=t, local=(t == 'Lions'), minn=20, cat='team')
    m = {pid: sum(x['pyd'] for x in gs if x['opp'] == t and x['pyd'] >= 300) for pid, gs in gfeat.items() if any(x['opp'] == t and x['pyd'] >= 300 for x in gs)}
    add(f'Name a quarterback who threw for 300+ yards against the {t}', 'vs300p', m, team=t, local=(t == 'Lions'), minn=15, cat='team')
# quarterback starts (game schedules, 1999 on)
qs_sb, qs_po, qs_rk, qs_tm = defaultdict(int), defaultdict(int), defaultdict(int), defaultdict(set)
for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
    y = int(r['season'])
    if y < 1999 or r['home_score'] in ('', 'NA'): continue
    for side in ('home', 'away'):
        nm, g, t = r[side + '_qb_name'], r[side + '_qb_id'], TEAM.get(r[side + '_team'])
        if not nm: continue
        pid = person(g if g not in ('', 'NA') else '', '', nm)
        if t: qs_tm[pid].add(t)
        if r['game_type'] == 'SB': qs_sb[pid] += 1
        if r['game_type'] != 'REG': qs_po[pid] += 1
        elif rk_year.get(pid) == y: qs_rk[pid] += 1
add('Name a quarterback who started a Super Bowl (1999 on)', 'qsb', dict(qs_sb), minn=15, cat='more')
add('Name a quarterback who started a playoff game (1999 on)', 'qpo', dict(qs_po), cat='more')
add('Name a quarterback who started a game as a rookie (1999 on)', 'qrk', dict(qs_rk), cat='more')
add('Name a quarterback who started games for 4+ teams (1999 on)', 'q4t', {pid: len(ts) for pid, ts in qs_tm.items() if len(ts) >= 4}, minn=15, cat='more')
# colleges in Michigan (local)
MI = ('Michigan', 'Michigan State', 'Western Michigan', 'Central Michigan', 'Eastern Michigan', 'Ferris State', 'Saginaw Valley State', 'Northern Michigan University', 'Wayne State', 'Michigan Tech University', 'Hillsdale', 'Grand Valley State', 'Northwood')
MI2 = set(MI) | {'Grand Valley', 'Wayne State, Mich.', 'Northwood, Mich.', 'Albion College', 'Olivet College', 'Alma College'}
m = {pid: gval(pid) for pid in seasons if seasons[pid] and any(c in MI2 and c not in ('Michigan', 'Michigan State') for c in colleges(pid))}  # any school, in any order
add('Name a pro player from a Michigan college other than Michigan or Michigan State (1999 on)', 'mic', m, local=True, minn=20, cat='col')

# ================= toward 5,000: seasons, colleges, positions, special games =================
TL = lambda t, y: 'Oilers' if t == 'Titans' and y <= 1998 else t   # team name at the time
# --- every team's season, 1980 on: "Name a player on the 1986 Bears" ---
for (t, y), pids_ in sorted(tseason.items()):
    if y >= CUR: continue
    add(f'Name a player on the {y} {TL(t, y)}', 'tsn', {pid: gval(pid) + 10 * cav(pid) for pid in pids_}, team=t, local=(t == 'Lions'), minn=25, cat='season')
ros_y = defaultdict(set)
for y in range(1980, 1999):
    fp = f'{DL}/roster_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        t = fr(r['team'], y); nm = r['full_name']
        if not t or not nm or not old_keep(r, y, t, nm): continue
        pid = old_pid(r, nm)
        ros_y[(t, y)].add((pid, r['position']))
for r in RES_ADD:
    if r['season'] < 1999: ros_y[(r['team'], r['season'])].add((res_pid(r), ''))
for (t, y), mem in sorted(ros_y.items()):
    add(f'Name a player on the {y} {TL(t, y)}', 'tsn', {pid: qyr(pid) + 1 for pid, _ in mem}, team=t, local=(t == 'Lions'), minn=25, cat='season')
# --- pre-1999 team x position ---
OP = {'QB': 'quarterback', 'RB': 'running back', 'WR': 'wide receiver', 'TE': 'tight end', 'LB': 'linebacker', 'DL': 'defensive lineman', 'DB': 'defensive back'}
OPMAP = {'QB': 'QB', 'RB': 'RB', 'FB': 'RB', 'HB': 'RB', 'WR': 'WR', 'TE': 'TE', 'LB': 'LB', 'OLB': 'LB', 'ILB': 'LB', 'MLB': 'LB', 'DL': 'DL', 'DE': 'DL', 'DT': 'DL', 'NT': 'DL', 'DB': 'DB', 'CB': 'DB', 'S': 'DB', 'SS': 'DB', 'FS': 'DB'}
_rp = defaultdict(set)   # a reserve man's position: his roster rows, else the draft file
for mem in ros_y.values():
    for pid, pos in mem:
        if pos in OPMAP: _rp[pid].add(OPMAP[pos])
for r in RES_ADD:
    if r['season'] < 1999:
        pid = res_pid(r); g_ = _rp.get(pid) or {OPMAP.get(oldr.get(pid, {}).get('position'))}
        if len(g_) == 1 and None not in g_: ros_y[(r['team'], r['season'])].add((pid, next(iter(g_))))
tpos = defaultdict(lambda: defaultdict(float))
for (t, y), mem in ros_y.items():
    dcd = 1980 if y <= 1989 else 1990
    for pid, pos in mem:
        g = OPMAP.get(pos)
        if g: tpos[(t, dcd, g)][pid] = tpos[(t, dcd, g)].get(pid, 1) + qyr(pid)
for (t, dcd, g), m in sorted(tpos.items()):
    when = 'in the 1980s' if dcd == 1980 else 'from 1990 to 1998'
    lab = 'Oilers' if t == 'Titans' else t
    add(f'Name {an(lab)} {lab} {OP[g]} {when}', 'otp', dict(m), team=t, local=(t == 'Lions'), minn=10 if g != 'QB' else 6, cat='era')
# --- 2020s team x position ---
inn20 = lambda s: 2020 <= s['y'] < CUR
teamq(lambda s: inn20(s) and s['car'] >= 1 and ISRB(s), lambda s: s['ryd'] + 20*s['rtd'], 'Name a running back who had a carry for the {t} from 2020 to ' + str(CUR - 1), 'erb2020', minn=10, cat='team')
teamq(lambda s: inn20(s) and s['rec'] >= 1 and s['pos'] == 'WR', lambda s: s['recyd'] + 20*s['rectd'], 'Name a wide receiver who caught a pass for the {t} from 2020 to ' + str(CUR - 1), 'ewr2020', minn=12, cat='team')
teamq(lambda s: inn20(s) and s['sk'] >= 0.5, lambda s: s['sk'], 'Name a player who recorded a sack for the {t} from 2020 to ' + str(CUR - 1), 'esk2020', minn=15, cat='team')
teamq(lambda s: inn20(s) and s['di'] >= 1, lambda s: s['di'], 'Name a player who intercepted a pass for the {t} from 2020 to ' + str(CUR - 1), 'eint2020', minn=12, cat='team')
# --- team single-season marks (1999 on) ---
teamq(lambda s: s['recyd'] >= 1000, lambda s: s['recyd'], 'Name a player with a 1,000-yard receiving season for the {t}', 't1kw', minn=8)
teamq(lambda s: s['ryd'] >= 1000, lambda s: s['ryd'], 'Name a player with a 1,000-yard rushing season for the {t}', 't1kr', minn=8)
teamq(lambda s: s['sk'] >= 8, lambda s: s['sk'], 'Name a player with an 8-sack season for the {t}', 't8s', minn=8)
teamq(lambda s: s['pyd'] >= 3000, lambda s: s['pyd'], 'Name a quarterback with a 3,000-yard passing season for the {t}', 't3kp', minn=8)
teamq(lambda s: ALLT(s) >= 8, ALLT, 'Name a player who scored 8+ touchdowns in a season for the {t}', 't8td', minn=8)
# --- team first-round picks by decade ---
for y0, y1 in [(2000, 2009), (2010, 2019)]:
    teamq(lambda s, y0=y0, y1=y1: s['rd'] == 1 and y0 <= s['y'] <= y1, dval, 'Name a player the {t} drafted in the first round from ' + f'{y0} to {y1}', f'tdr1{y0}', minn=8, cat='more', src=dsrc)
    teamq(lambda s, y0=y0, y1=y1: s['rd'] in (2, 3) and y0 <= s['y'] <= y1, dval, 'Name a player the {t} drafted in the 2nd or 3rd round from ' + f'{y0} to {y1}', f'tdr23{y0}', minn=12, cat='more', src=dsrc)
# --- league marks by season ---
for y in range(1999, CUR):
    ins = lambda s, y=y: s['y'] == y
    S_ = lambda cond, val, text, kind: leagueq(lambda s, cond=cond, ins=ins: ins(s) and cond(s), val, text, kind, cat='season')
    S_(lambda s: s['ryd'] >= 1000, lambda s: s['ryd'], f'Name a player who ran for 1,000+ yards in {y}', f'y1kr')
    S_(lambda s: s['recyd'] >= 1000, lambda s: s['recyd'], f'Name a player with 1,000+ receiving yards in {y}', f'y1kw')
    S_(lambda s: s['sk'] >= 8, lambda s: s['sk'], f'Name a player with 8+ sacks in {y}', f'y8s')
    S_(lambda s: s['pyd'] >= 3500, lambda s: s['pyd'], f'Name a quarterback who threw for 3,500+ yards in {y}', f'y35p')
    S_(lambda s: s['di'] >= 4, lambda s: s['di'], f'Name a player with 4+ interceptions in {y}', f'y4i')
    S_(lambda s: ALLT(s) >= 8, ALLT, f'Name a player who scored 8+ touchdowns in {y}', f'y8td')
    S_(lambda s: s['rec'] >= 80, lambda s: s['rec'], f'Name a player with 80+ catches in {y}', f'y80c')
    leagueq(lambda s, y=y: s['y'] == y and s['td'] >= 1, lambda s: s['td'], f'Name a player who scored a touchdown in the {y} playoffs', 'ypo', cat='season', src=post)
# --- college x position (1999 on) ---
CP = {'QB': 'quarterback', 'RB': 'running back', 'WR': 'wide receiver', 'TE': 'tight end', 'LB': 'linebacker', 'DL': 'defensive lineman', 'DB': 'defensive back', 'OL': 'offensive lineman', 'SPEC': 'kicker or punter'}
cpos = defaultdict(dict)
for pid in {p_ for p_, ss in seasons.items() if ss} | set(onteam):  # roster-only linemen too (Victor Rogers)
    for g in pgroups(pid):  # every position he played, not only today's label (Myles Garrett is a defensive lineman)
        if g in CP:
            for c in colleges(pid): cpos[(c, g)][pid] = gval(pid)
for (c, g), m in sorted(cpos.items()):
    add(f'Name {an(CP[g])} {CP[g]} who went to college at {c} (1999 on)', 'cpos', m, local=c in ('Michigan', 'Michigan State'), minn=15, cat='col')
# --- team x college (1999 on) ---
tcol = defaultdict(dict)
for pid, ts in onteam.items():
    for c in colleges(pid):
        for t in ts: tcol[(t, c)][pid] = gval(pid)
for (t, c), m in sorted(tcol.items()):
    add(f'Name {an(t)} {t} player who went to college at {c} (1999 on)', 'tcol', m, team=t, local=(t == 'Lions' or c in ('Michigan', 'Michigan State')), minn=12, cat='col')
# --- played for both: any two teams with 25+ shared players ---
TEAMS = sorted(set(TEAM.values())); divs = {frozenset(p) for d in DIV for p in [(d[i], d[j]) for i in range(4) for j in range(i + 1, 4)]}
for i in range(len(TEAMS)):
    for j in range(i + 1, len(TEAMS)):
        a_, b_ = TEAMS[i], TEAMS[j]
        if frozenset((a_, b_)) in divs: continue
        m = {pid: rval(pid) for pid, ts in allteam.items() if a_ in ts and b_ in ts}
        add(f'Name a player who played for both the {a_} and the {b_}', 'riv2', m, local=('Lions' in (a_, b_)), minn=35, cat='more')
# --- big games against each team: rushing and sacks ---
for t in TEAMS:
    m = {pid: sum(x['ryd'] for x in gs if x['opp'] == t and x['ryd'] >= 100) for pid, gs in gfeat.items() if any(x['opp'] == t and x['ryd'] >= 100 for x in gs)}
    add(f'Name a player with a 100-yard rushing game against the {t}', 'vs100r', m, team=t, local=(t == 'Lions'), minn=20, cat='team')
    m = {pid: sum(x['sk'] for x in gs if x['opp'] == t and x['sk'] >= 2) for pid, gs in gfeat.items() if any(x['opp'] == t and x['sk'] >= 2 for x in gs)}
    add(f'Name a player with a 2-sack game against the {t}', 'vs2sk', m, team=t, local=(t == 'Lions'), minn=20, cat='team')
# --- playoffs by team ---
teamq(lambda s: s['yd'] > 0, lambda s: s['yd'], 'Name a player who gained yards for the {t} in the playoffs (1999 on)', 'tpyd', minn=20, src=post)
# --- special games ---
SP = lambda cond, val, text, kind: leagueq(cond, val, text, kind, cat='feat', src=spec)
SP(lambda s: s['sp'] == 'sb' and s['td'] >= 1, lambda s: s['td'], 'Name a player who scored a touchdown in a Super Bowl (1999 on)', 'sbtd')
SP(lambda s: s['sp'] == 'sb' and s['rec'] >= 1, lambda s: s['wyd'] + 1, 'Name a player who caught a pass in a Super Bowl (1999 on)', 'sbrec')
SP(lambda s: s['sp'] == 'sb' and s['sk'] >= 0.5, lambda s: s['sk'], 'Name a player with a sack in a Super Bowl (1999 on)', 'sbsk')
SP(lambda s: s['sp'] == 'sb' and s['ptd'] >= 1, lambda s: s['ptd'], 'Name a player who threw a touchdown pass in a Super Bowl (1999 on)', 'sbptd')
SP(lambda s: s['sp'] == 'tg' and s['td'] >= 1, lambda s: s['td'], 'Name a player who scored a touchdown on Thanksgiving (1999 on)', 'tgtd')
SP(lambda s: s['sp'] == 'tg' and s['wyd'] >= 100, lambda s: s['wyd'], 'Name a player with a 100-yard receiving game on Thanksgiving (1999 on)', 'tg100')
SP(lambda s: s['sp'] == 'tg' and s['ptd'] >= 1, lambda s: s['ptd'], 'Name a player who threw a touchdown pass on Thanksgiving (1999 on)', 'tgptd')
SP(lambda s: s['sp'] == 'xmas' and s['td'] >= 1, lambda s: s['td'], 'Name a player who scored a touchdown on Christmas Day (1999 on)', 'xmtd')
SP(lambda s: s['sp'] == 'mnf' and s['ryd'] >= 100, lambda s: s['ryd'], 'Name a player with a 100-yard rushing game on Monday night (1999 on)', 'mnfr')
SP(lambda s: s['sp'] == 'mnf' and s['wyd'] >= 150, lambda s: s['wyd'], 'Name a player with a 150-yard receiving game on Monday night (1999 on)', 'mnfw')
SP(lambda s: s['sp'] == 'mnf' and s['ptd'] >= 3, lambda s: s['ptd'], 'Name a quarterback who threw 3+ touchdowns on Monday night (1999 on)', 'mnfp')
SP(lambda s: s['sp'] == 'mnf' and s['di'] >= 1, lambda s: s['di'], 'Name a player with an interception on Monday night (1999 on)', 'mnfi')
# --- head coach eras: players on a coach's teams (3+ seasons, 1999 on) ---
cten = defaultdict(set)
for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
    y = int(r['season'])
    if y < 1999 or y >= CUR + 1: continue
    for side in ('home', 'away'):
        t = TEAM.get(r[side + '_team'])
        if t and r[side + '_coach']: cten[(rcoach(r, side), t)].add(y)
cgames = defaultdict(lambda: defaultdict(int))  # (team, season) -> coach -> games coached
for (y_, w_, t_), c_ in gcoach.items():
    if t_ and int(y_) >= 1999: cgames[(t_, int(y_))][c_] += 1
for (c, t), ys in sorted(cten.items()):
    if len(ys) < 3: continue
    # players who played a game for this coach; players with no games (injured reserve, linemen) count only in seasons he coached every game
    m = {pid: n for pid, n in underc.get((c, t), {}).items()}
    for y in ys:
        if len(cgames[(t, y)]) != 1: continue
        for pid in tseason.get((t, y), ()):
            if pid not in m: m[pid] = 1
    add(f'Name a player who played for the {t} under {c}', 'hcp', {pid: v + gval(pid) / 200 for pid, v in m.items()}, team=t, local=(t == 'Lions'), minn=40, cat='more')
# --- first names by position (1999 on) ---
fn = defaultdict(dict)
for pid, ss in seasons.items():
    if not ss: continue
    pr = players.get(pid, {}); nm = (names.get(pid, '').split(' ')[0] or pr.get('first_name') or '').strip()
    for g in pgroups(pid):
        if nm and g in ('QB', 'RB', 'WR', 'TE', 'LB', 'DB', 'DL'): fn[(nm, g)][pid] = gval(pid)
for (nm, g), m in sorted(fn.items()):
    add(f'Name {an(CP[g])} {CP[g]} whose first name is {nm} (1999 on)', 'fn', m, minn=15, cat='feat')


# --- quarterback connections from play-by-play (1999 on): who caught, intercepted or sacked whom ---
conn = defaultdict(lambda: defaultdict(float)); qbn = {}
for y in range(1999, CUR + 1):
    fp = f'{DL}/pbp/pbp_{y}.csv'
    if not os.path.exists(fp): continue
    for r in csv.DictReader(open(fp, encoding='utf-8')):
        qb = person(r['qb'], '', r['qb_name']); o = person(r['other'], '', r['other_name'])
        conn[(r['kind'], qb)][o] += f(r['n'])
# the three 1999-2000 games missing from play-by-play (verify/missing_games.csv box scores): Ray Lewis sacked Kurt Warner in the 1999 opener
MGF = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'missing_games.csv')
if os.path.exists(MGF):
    mg = list(csv.DictReader(open(MGF, encoding='utf-8')))
    keys = {(r['season'], r['week']) for r in mg}
    wid = {}
    for r in csv.DictReader(open(f'{DL}/weekly_all.csv', encoding='utf-8')):
        if (r['season'], str(int(float(r['week'])))) in keys: wid[(r['season'], str(int(float(r['week']))), r['team'], pnorm0(r['player_display_name']))] = r['player_id']
    games = defaultdict(list)
    for r in mg:
        r['pid'] = wid.get((r['season'], r['week'], r['team'], pnorm0(r['name'])))
        if r['pid']: games[r['game_id']].append(r)
    n_mg = 0
    for gid, rows in games.items():
        for tm in {r['team'] for r in rows}:
            qbs = [r for r in rows if r['team'] == tm and f(r['attempts']) > 0]
            if len(qbs) != 1:  # two passers (Johnson and Flutie): an interception or a TD catch still goes to the only one who threw one
                for col_, kind_ in (('passing_interceptions', 'int'), ('passing_tds', 'td')):
                    thr = [q_ for q_ in qbs if f(q_.get(col_, 0)) > 0]
                    if len(thr) != 1: continue
                    q1 = thr[0]['pid']
                    for r in rows:
                        if kind_ == 'int' and r['team'] != tm and f(r['def_interceptions']): conn[('int', q1)][r['pid']] += f(r['def_interceptions']); n_mg += 1
                        if kind_ == 'td' and r['team'] == tm and r['pid'] != q1 and f(r['receiving_tds']): conn[('td', q1)][r['pid']] += f(r['receiving_tds']); n_mg += 1
                continue
            qb = qbs[0]['pid']
            for r in rows:
                if r['team'] == tm and r['pid'] != qb:
                    if f(r['receiving_tds']): conn[('td', qb)][r['pid']] += f(r['receiving_tds']); n_mg += 1
                    if f(r['receptions']): conn[('rec', qb)][r['pid']] += f(r['receptions'])
                elif r['team'] != tm:
                    if f(r['def_sacks']): conn[('sack', qb)][r['pid']] += f(r['def_sacks']); n_mg += 1
                    if f(r['def_interceptions']): conn[('int', qb)][r['pid']] += f(r['def_interceptions']); n_mg += 1
    print('connections added from the three box scores:', n_mg)
# catch-and-lateral touchdowns: the scorer gets the touchdown pass, as the NFL scores it (the cached 1999-2025 summaries credit the man who caught it;
# fetch_pbp.py does it right from this season on). Josh Allen's 2024 lateral back to himself was his own receiving TD, so Cooper loses it and nobody gains.
LAT_TD = [('Daunte Culpepper', 'Randy Moss', 'Moe Williams'), ('Aaron Brooks', 'Donte Stallworth', 'Jerome Pathon'), ('Bryce Petty', 'Brandon Marshall', 'Bilal Powell'),
          ('Ryan Tannehill', 'Kenny Stills', 'Kenyan Drake'), ('Jared Goff', 'Amon-Ra St. Brown', 'Jahmyr Gibbs'), ('Jared Goff', 'Amon-Ra St. Brown', 'Jameson Williams'),
          ('Josh Allen', 'Amari Cooper', None)]
for qn_, rn_, sn_ in LAT_TD:
    hit_ = False
    for (k_, qb_), m_ in conn.items():
        if k_ != 'td' or names.get(qb_) != qn_: continue
        rp_ = [p_ for p_ in m_ if names.get(p_) == rn_]
        if not rp_: continue
        m_[rp_[0]] -= 1
        if m_[rp_[0]] <= 0: del m_[rp_[0]]
        if sn_:
            sp_ = [p_ for p_ in conn[('rec', qb_)] if names.get(p_) == sn_] or [p_ for p_ in seasons if names.get(p_) == sn_ and seasons[p_]]
            if sp_: m_[sp_[0]] += 1
        hit_ = True; break
    if not hit_: print('LAT_TD: not found', qn_, rn_)
qname = lambda pid: names.get(pid, pid)
for (kind, qb), m in sorted(conn.items(), key=lambda kv: (kv[0][0], qname(kv[0][1]))):
    if qb not in seasons or not seasons[qb]: continue
    nm = qname(qb); lq = sum(1 for s_ in seasons.get(qb, []) if s_['team'] == 'Lions') >= 3
    if kind == 'td': add(f'Name a player who caught a touchdown pass from {nm}', 'ctd', dict(m), local=lq, minn=15, cat='conn', subj=qb)
    elif kind == 'int': add(f'Name a player who intercepted a pass from {nm}', 'cint', dict(m), local=lq, minn=25, cat='conn', subj=qb)
    elif kind == 'sack': add(f'Name a player who sacked {nm}', 'csk', dict(m), local=lq, minn=40, cat='conn', subj=qb)
    elif kind == 'rec' and len(m) >= 90: add(f'Name a player who caught a pass from {nm}', 'crec', dict(m), local=lq, minn=90, cat='conn', subj=qb)
tdby = defaultdict(lambda: defaultdict(float))
for (kind, qb), m in conn.items():
    if kind == 'td':
        for o, n in m.items(): tdby[o][qb] += n
for o, m in sorted(tdby.items(), key=lambda kv: qname(kv[0])):
    if o in seasons and seasons[o]: add(f'Name a player who threw a touchdown pass to {qname(o)}', 'ctdto', dict(m), minn=10, cat='conn', subj=o)

# colleges
col = defaultdict(dict)
in99 = {pid for pid, ss in seasons.items() if any(s_['y'] >= 1999 for s_ in ss)} | set(onteam)  # the question says 1999 on: Montana and Theismann don't count
for pid in in99:
    for c in colleges(pid): col[c][pid] = sum(s['val'] for s in seasons.get(pid, [])) or 0.5
for c, m in sorted(col.items()):
    if len(m) >= 45:
        add(f'Name a pro player who went to college at {c}', 'col', m, local=c in ('Michigan', 'Michigan State'), cat='col')
# teams that won a Super Bowl, 1980 through last season (1980-98 from verify/pre1999, checked twice; 1999 on from the schedule file,
# checked against ESPN's list on Dec 23). All 32 teams go in the names list, so a team that never won reads "No gain", not a typo.
FULL = {'Cardinals': 'Arizona Cardinals', 'Falcons': 'Atlanta Falcons', 'Ravens': 'Baltimore Ravens', 'Bills': 'Buffalo Bills', 'Panthers': 'Carolina Panthers',
        'Bears': 'Chicago Bears', 'Bengals': 'Cincinnati Bengals', 'Browns': 'Cleveland Browns', 'Cowboys': 'Dallas Cowboys', 'Broncos': 'Denver Broncos',
        'Lions': 'Detroit Lions', 'Packers': 'Green Bay Packers', 'Texans': 'Houston Texans', 'Colts': 'Indianapolis Colts', 'Jaguars': 'Jacksonville Jaguars',
        'Chiefs': 'Kansas City Chiefs', 'Raiders': 'Las Vegas Raiders', 'Chargers': 'Los Angeles Chargers', 'Rams': 'Los Angeles Rams', 'Dolphins': 'Miami Dolphins',
        'Vikings': 'Minnesota Vikings', 'Patriots': 'New England Patriots', 'Saints': 'New Orleans Saints', 'Giants': 'New York Giants', 'Jets': 'New York Jets',
        'Eagles': 'Philadelphia Eagles', 'Steelers': 'Pittsburgh Steelers', '49ers': 'San Francisco 49ers', 'Seahawks': 'Seattle Seahawks',
        'Buccaneers': 'Tampa Bay Buccaneers', 'Titans': 'Tennessee Titans', 'Washington': 'Washington Commanders'}
sbwins = Counter(); sbrecent = Counter()   # recent titles make a team better known (the Chiefs and Eagles)
PRE_SB = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'pre1999', 'super_bowls_1980_1998.csv')
if os.path.exists(PRE_SB):
    for r in csv.DictReader(open(PRE_SB, encoding='utf-8')):
        nick = r['winner'].split()[-1]; nick = 'Washington' if nick in ('Redskins', 'Washington') else nick
        if nick in FULL: sbwins[nick] += 1
    for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')):
        if r['game_type'] == 'SB' and r['home_score'] not in ('', 'NA') and int(r['season']) >= 1999:
            w = r['home_team'] if int(r['home_score']) > int(r['away_score']) else r['away_team']
            if TEAM.get(w): sbwins[TEAM[w]] += 1
            if TEAM.get(w) and int(r['season']) >= 2015: sbrecent[TEAM[w]] += 1
    tkey = {}
    for nick, full in FULL.items():
        k = 'T:' + nick; names[k] = full; seasons.setdefault(k, []); extra_fame[k] += 3000 + 1500 * sbwins[nick] + 1500 * sbrecent[nick]; tkey[nick] = k
    add('Name a team that won a Super Bowl (1980 on)', 'sbteam', {tkey[n]: w + 1.5 * sbrecent[n] for n, w in sbwins.items()}, minn=12, cat='more')
FIXQ = {
    'Name a Lions running back from 1990 to 1998': ([], ['James Jones', 'Scott Lockwood']),  # 1993 camp only / 1992 with the Patriots
    'Name a pro player who went to college at Maryland': (['Kevin Glover|00-0006050', 'Corey Bullock|00-0039242', 'Bruce Campbell|00-0027707'], []),  # played, no stat line
    'Name a player who scored a touchdown for Washington this season': (['Jordan Magee|00-0039368'], []),  # fumble-return TD on a kickoff, week 12
    'Name a player on the 2024 Lions': (['Loren Strickland|00-0039448', 'Parker Hesse|00-0035572', 'Abraham Beauplan|00-0038800', 'Jamarco Jones|00-0034729', 'James Mitchell|00-0037282'], []),
    'Name a player who played in a game at age 40 or older': (['Jon Weeks|00-0027224', 'Morgan Cox|00-0027557'], []),  # long snappers, no stat line
    'Name a player on the 2006 Falcons': (['Austin King|00-0022014', 'Kevin Youngblood|00-0022952'], []),
    'Name a player who played in 15+ seasons since 1999': (['Don Muhlbach|00-0022455', 'John Abraham|00-0019546', 'James Harrison|00-0020712', 'Jon Weeks|00-0027224', 'Morgan Cox|00-0027557', 'Josh Harris|00-0028845', 'L.P. LaDouceur|00-0023298', 'Patrick Mannelly|00-0010341'], []),
    'Name a Packers player who went to college at Michigan': (['Ben Braden|00-0033490'], []),
    'Name a player who scored a touchdown for the Commanders this season': (['Jordan Magee|00-0039368'], []),
    # a whole season on injured reserve or PUP counts (Andrew's roster rule); nflverse has no roster row for these seasons
    'Name a player on the 2014 49ers': (['NaVorro Bowman|00-0027894'], []), 'Name a player on the 2014 Cowboys': (['Sean Lee|00-0027663'], []),
    'Name a player on the 2008 Steelers': (['Charlie Batch|00-0000865', 'Roy Lewis|00-0025848'], []),
    # twenty-agent audit: games and seasons the stat lines undercount (official game logs; long snappers by seasons on the team)
    'Name a player who played 200+ games since 1999': (['Randy Moss|00-0011754', 'Jason Taylor|00-0016112', 'Donald Driver|00-0004541', 'Andrew Whitworth|00-0024270', 'Jason Peters|00-0022531'], []),
    # quarterbacks the position filter misses: Tupa in the 1999 Jets opener, Hinton's 2020 start for Denver
    'Name a quarterback who threw a pass for the Jets': (['Tom Tupa|00-0016683'], []), 'Name a quarterback who threw a pass for the Jets from 1999 to 2009': (['Tom Tupa|00-0016683'], []),
    'Name a quarterback who threw a pass for the Broncos': (['Kendall Hinton|00-0035864'], []),
    # 1999 rows with no id, and cut or practice-squad players who played games (statscrew / PFR game logs)
    'Name a wide receiver who caught a pass for the Saints': (['P.J. Franklin|PJFranklin1999'], []), 'Name a player on the 1999 Saints': (['P.J. Franklin|PJFranklin1999'], []),
    'Name a player on the 1999 Falcons': (['Derrick Gardner|DerrickGardner1999'], []), 'Name a player on the 1999 Giants': (['Tre Thomas|00-0016335'], []),
    'Name a player on the 2000 Seahawks': (['Matt Lytle|00-0010206'], []), 'Name a player on the 2000 Vikings': (['Roy Barker|00-0000758', 'Matt Cercone|00-0002850'], []),
    'Name a player on the 2001 Dolphins': (['Zebbie Lethridge|00-0009822'], []), 'Name a player on the 2000 Rams': (['Lionel Barnes|00-0000780', 'Fernando Smith|00-0015171'], []),
    'Name a player on the 2012 Rams': (['Ty Nsekhe|00-0029709'], []),
    'Name a player on the 2010 Bears': (['Johan Asiata|00-0026551'], []),
    'Name a player on the 2010 Titans': (['Ryan Durand|00-0026955'], []), 'Name a player on the 2006 Dolphins': (['Jason Rader|00-0022483'], []),
    'Name a player on the 2010 Cardinals': (['Alfonso Smith|00-0027346'], []),
}
# missing-names audit (Dec 25; Andrew picked "Everything"): typed adds and removals by question id (verify/names_fix.csv)
NF_ADD, NF_REM, NF_LOG = defaultdict(list), defaultdict(set), Counter()
NF_BAD = []
def _nf_pid(r):
    g, p, nm = r['game_id'].strip(), r['player_id'].strip(), r['name'].strip()
    if g and g in names: return g
    if p and (p in seasons or p in players): return person(p, players.get(p, {}).get('pfr_id', ''), nm)
    if g.startswith('X:00-'): return person(g[2:], '', nm)
    if re.fullmatch(r'X:[A-Za-z]{4}[A-Za-z]{2}\d\d', g): return person('', g[2:], nm)
    if g.startswith('X:'):
        if g not in names: names[g] = nm; seasons.setdefault(g, [])
        return g
    if g: return person(g, '', nm)
    c_ = [k_ for k_, v_ in names.items() if v_ == nm and k_.startswith('X:')]
    if len(c_) == 1: return c_[0]
    k_ = 'X:' + nm + '|'
    if k_ not in names: names[k_] = nm; seasons.setdefault(k_, [])
    return k_
_nff = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'names_fix.csv')
if os.path.exists(_nff):
    for r in csv.DictReader(open(_nff, encoding='utf-8')):
        if r['action'] == 'remove':
            g_ = r['game_id'] if r['game_id'] in names else (r['player_id'] or r['game_id'])
            NF_REM[r['question_id']].add(g_); continue
        p_ = _nf_pid(r)
        if norm(names.get(p_, '')) != norm(r['name']) and _nk(names.get(p_, '')) != _nk(r['name']): NF_BAD.append((r['question_id'], r['name'], p_, names.get(p_)))
        NF_ADD[r['question_id']].append(p_)
for adds_, _r in FIXQ.values():  # make sure every typed addition has an id before fame and the names list are set
    for x_ in adds_:
        nm_, _, g_ = x_.partition('|')
        if g_ and g_ not in names: person(g_, players.get(g_, {}).get('pfr_id', ''), nm_)
        elif g_ and re.fullmatch(r'[A-Z][a-z]?\.\s?[A-Z][A-Za-z\'-]+', names.get(g_, '')): names[g_] = nm_   # a stub name from a row with none (T.Thomas is Tre Thomas)
SHOW_NAME = {'00-0029660': 'T.J. Graham', '00-0035298': 'Scotty Miller', '00-0021530': 'Scottie Vines', '00-0027050': 'DeAndre Levy', '00-0035547': 'Jody Fortson', '00-0009001': 'N.D. Kalu', 'X:00-0024416': 'T.J. Williams', 'X:DeVrTy20': 'Tyson DeVree', '00-0028650': 'Joe Lefeged', '00-0037451': 'Rodney Williams'}   # the name fans know (fact check, Dec 25)
for g_, n_ in SHOW_NAME.items():
    if g_ in names: names[g_] = n_
compute_fame()
pids = sorted(seasons, key=lambda p: -fame[p])
idx = {p: i for i, p in enumerate(pids)}
keep_ids = set()
if SCHED and os.path.exists(SCHED):
    try: keep_ids = {i for k, v in json.load(open(SCHED)).items() if int(k) <= (TODAY - date(2026, 12, 21)).days + 3 for i in v}  # days already played, today and the next two keep theirs
    except Exception: pass
DROP_Q = {'cpos:name-a-defensive-lineman-who-went-to-college-at-hinds-cc-1999-on'}   # Andrew, Dec 26: "Drop it" (junior college data too thin for a complete list)
qs = []
SUBJ_TOP = {'ctdto': 700}  # a connection question is only fair when the player it names is well known
dropped = Counter()
ERA_RX = re.compile(r'\b(19|20)\d\d\b|this season|since|\((19|20)\d\d on\)|19[89]0s')
FROM_K = {'cfo': '(2000 on)', 'cbe': '(2000 on)', 'cve': '(2000 on)', 'ttr': '(2002 on)', 'ldlate': '(1980 on)', 'ldapo': '(1980 on)', 'ldapd': '(1980 on)', 'tdpb': '(1980 on)'}
ALL_K = {'riv', 'riv2', 'hof', 'm100', 'mqb40', 'mwr20', 'md20', 'mrbte', 'mkp', 'mol', 'tm10'}  # these already reach back to 1980, or are contracts
labeled = 0
for i_, (text, kind, team, local, cat, members, subj) in enumerate(pending):
    rk_ = (players.get(subj or '', {}).get('rookie_season') or '0')
    if subj and rk_.isdigit() and int(rk_) >= 1999: continue  # Trevor Lawrence's passes all come after 1999
    if kind not in ALL_K and not ERA_RX.search(text):
        pending[i_] = (text + ' ' + FROM_K.get(kind, '(1999 on)'), kind, team, local, cat, members, subj); labeled += 1
print('year labels added:', labeled)
# a short line under the question that says what counts (ten-agent audit: players shouldn't have to guess the rule)
ROSTER_K = {'tsn', 'oros', 'otp', 'osb', 'osball', 'sb'}
GAME_K = {'riv', 'riv2', 'jn', 'jl'}
PLAYOFF_K = {'lrt', 'lst', 'lwrp', 'lrbp', 'lqbtd', 'ldtd', 'xdbtd'}   # 'ever did' questions that take playoff plays
def note_for(kind, text, cat):  # one line per kind (twenty-agent audit's notes table)
    yrs_ = [int(x) for x in re.findall(r'\b(19[89]\d|20[0-2]\d)s?\b', text)]   # "in the 1980s" counts as 1980
    old_ = bool(yrs_) and max(yrs_) <= 1998
    if kind == 'sbteam': return 'Super Bowl XV (January 1981) on.'
    if kind in ('hc100', 'q4t', 'mnfi', 'mnfp', 'mnfr', 'mnfw'): return 'Playoff games count too.'          # fact check, Dec 26
    if kind == 'osk1980': return 'Regular season only. Sacks from 1980 and 1981 count too.'
    if kind in ('st2r', 'qrk', 'olead', 'op4k') or kind.startswith(('oru', 'orec', 'osk', 'oint', 'optd')): return 'Regular season only.'
    if kind == 'mic': return 'Anyone on an NFL roster from 1999 on counts.'
    if kind in ('ldapo', 'ldapd'): return 'Associated Press first team. Supplemental draft picks count.'
    if kind.startswith('oap'): return 'Associated Press first team.'
    if kind == 'tm10': return "Franchise tags count. Fifth-year options and deals taken over in a trade don't."
    if kind in ('osbqb', 'osbmvp', 'osbhc'): return 'Super Bowl XV (January 1981) to Super Bowl XXXIII.'
    if kind == 'ypo': return 'Playoff games only.'
    if kind == 'awd': return 'Associated Press awards for the 1980 to 2025 seasons.'
    if kind in ('tsn', 'oros', 'otp') and old_: return "Anyone on the season roster counts."   # the 1980-98 files don't list injured reserve
    if kind in ('osb', 'osball'): return 'Anyone on the season roster counts, injured reserve included.'
    if kind in ROSTER_K: return 'Anyone on the season roster counts, injured reserve included.'
    if kind == 'tcol': return "Anyone on the team's roster from 1999 on counts, injured reserve included."
    if kind in ('col', 'cpos'): return 'Anyone on an NFL roster from 1999 on counts.'
    if kind == 'tm6': return 'Only teams he played a game for from 1999 on count.'
    if kind in GAME_K: return 'He has to have played in a game.'
    if kind in ('sbrec', 'sbsk', 'sbtd', 'sbptd', 'qsb', 'hcsb'): return 'Super Bowl XXXIV (January 2000) on.'
    if kind in ('ctd', 'crec', 'csk', 'cint', 'ctdto'): return 'Only games from 1999 on count. Playoff games count too.' if '1999 on' in text else 'Playoff games count too.'
    if kind.startswith('vs'): return 'Playoff games count too.'
    if kind == 'tpyd': return "Rushing, receiving or passing yards. Returns don't count."
    if kind.startswith('gp'): return 'Playoff games only, Super Bowls included.'
    if kind in ('tgtd', 'tg100', 'tgptd'): return 'Thanksgiving Day games.'
    if kind.startswith('xm'): return 'Christmas Day games.'
    if kind in PLAYOFF_K: return 'Playoff games count too.'
    if kind == 'ltrcur': return 'Any trade in 2026, offseason included.'
    if kind == 'mcur': return 'Any deal signed in 2026: new deals, extensions and rookie deals.'
    if kind.startswith('ldy'): return None
    if cat == 'now' or 'this season' in text: return 'This regular season.'
    if kind.startswith(('tdr', 'otr', 'colr1', 'ldqb', 'ldwr', 'ldrb', 'ldte', 'oqb', 'otpb', 'tdpb', 'ldpb', 'ldap', 'ldlate')): return 'Supplemental draft picks count.' + (' Houston Oilers picks count.' if 'Titans' in text and not (yrs_ and min(yrs_) >= 1999 and '1980' not in text) else '')
    if kind == 'ld1': return 'Regular draft only.'
    if kind == 'fn': return 'First name as the player is listed.'
    if kind == 'hcp': return 'Seasons from 1999 on.'
    if kind.startswith(('ll', 'tll')): return 'Finished seasons only.'
    if kind == 'y8td': return 'Rushing, receiving, return and fumble recovery touchdowns, regular season.'
    if kind.startswith('rk') or kind in ('nrkc', 'nrkd', 'nrktd'): return 'Rookie means his first season on an NFL roster. Regular season only.'
    if kind == 'xp48': return 'At least 40 punts. Regular season only.'
    if kind.startswith(('g', 'tg')) and kind not in ('g',): return 'Playoff games count too.'
    if kind.startswith('k') or kind in ('c15',) or 'since 1999' in text: return 'Regular-season games from 1999 on.'
    if kind in ('tqb', 'trb', 'twr', 'tte') or kind.startswith(('eqb', 'erb', 'ewr', 'ete')): return "Regular season only. Position as listed on that season's roster."
    if kind in ('tsk', 'tint') or kind.startswith(('e', 't8', 't1kw', 't3kp')): return 'Regular season only.'
    if cat in ('lg', 'season') and kind.startswith(('l', 'x', 'y', 'rk')): return 'Regular season only.'
    return None
FIX_DONE = Counter()
def fpid(nm, prefer=None):
    c = [p_ for p_, n_ in names.items() if n_ == nm]
    if prefer: c = [p_ for p_ in c if prefer(p_)] or c
    return max(c, key=lambda p_: (fame.get(p_, 0), p_)) if c else None   # ties broken by id, so every run gives the same answer
for text, kind, team, local, cat, members, subj in pending:
    base_ = re.sub(r' \((19|20)\d\d on\)$', '', text).replace('the Washington', 'Washington')
    if base_ in FIXQ:
        adds, rems = FIXQ[base_]
        for nm_ in rems:
            for p_ in [p_ for p_ in members if names.get(p_) == nm_]: del members[p_]; FIX_DONE['removed'] += 1
        mv = sorted(members.values())[len(members) // 2] if members else 1
        for nm_ in adds:
            nm_, _, g_ = nm_.partition('|')
            if any(names.get(p_) == nm_ and (not g_ or p_ == g_ or p_.startswith('X:')) for p_ in members): continue
            p_ = (g_ if g_ in names else person(g_, players.get(g_, {}).get('pfr_id', ''), nm_)) if g_ else fpid(nm_)
            if p_: members[p_] = mv; FIX_DONE['added'] += 1
            else: print('FIXQ: no such player', nm_)
    qid0_ = kind + ':' + re.sub('[^a-z0-9]+', '-', text.replace('the Washington', 'Washington').lower()).strip('-')[:70]
    if qid0_ in NF_REM:
        for p_ in [p_ for p_ in members if p_ in NF_REM[qid0_]]: del members[p_]; NF_LOG['removed'] += 1
    if qid0_ in NF_ADD:
        mv = sorted(members.values())[len(members) // 2] if members else 1
        for p_ in NF_ADD[qid0_]:
            if p_ in members: NF_LOG['already in'] += 1
            else: members[p_] = mv; NF_LOG['added'] += 1
    if kind == 'tsn':  # one person under two ids (Jason Stewart, 2004 Colts): keep the better-known id
        byn = defaultdict(list)
        for p_ in members: byn[names.get(p_)].append(p_)
        for nm_, ps in byn.items():
            for p_ in sorted(ps, key=lambda x: (-fame.get(x, 0), x))[1:]: del members[p_]; FIX_DONE['merged'] += 1
    qid = kind + ':' + re.sub('[^a-z0-9]+', '-', text.replace('the Washington', 'Washington').lower()).strip('-')[:70]
    if subj and idx[subj] >= SUBJ_TOP.get(kind, 1200) and qid not in keep_ids: dropped['obscure subject'] += 1; continue
    if qid in DROP_Q: dropped['taken out at Andrew\'s ask'] += 1; continue
    vs_ = sorted(members.values()); med_ = vs_[len(vs_) // 2] if vs_ else 0
    lowk = kind in ('tsn', 'oros', 'col', 'tcol', 'cpos', 'osb', 'osball', 'otp')  # roster and college lists, where a lineman has almost no stat value
    sc = {p: (0.35*math.log1p(max(v, 0)) + 0.65*math.log1p(max(fame[p], 0)) - 0.5) if lowk and v < 0.2 * med_ else
             (0.65*math.log1p(max(v, 0)) + 0.35*math.log1p(max(fame[p], 0))) for p, v in members.items()}
    if kind in TEAMSHARE_K and team:   # what he did for this team, not his whole career
        sc = {p: 0.65*math.log1p(max(v, 0)*TSHARE.get((p, team), 1.0)) + 0.35*math.log1p(max(fame[p], 0)*TSHARE.get((p, team), 1.0)) for p, v in members.items()}
    order = sorted(members, key=lambda p: (-sc[p], idx.get(p, 10**9), p))   # deterministic: equal scores ordered by fame rank, then id
    text = text.replace('the Washington', 'Washington')
    qid = kind + ':' + re.sub('[^a-z0-9]+', '-', text.lower()).strip('-')[:70]
    q_ = dict(id=qid, t=text, k=kind, tm=team, l=local, c=cat, a=[idx[p] for p in order])
    nt_ = note_for(kind, text, cat)
    if nt_: q_['n'] = nt_
    qs.append(q_)
# near-duplicates: two questions with almost the same answers (say "led the Packers in sacks" and "8-sack season for the Packers") keep only the bigger one
sets = [set(q['a']) for q in qs]
byp = defaultdict(list)
for i, q in enumerate(qs):
    for p_ in q['a'][:5]: byp[p_].append(i)
gone = set()
for i in sorted(range(len(qs)), key=lambda i: -len(sets[i])):
    if i in gone: continue
    for j in {j for p_ in qs[i]['a'][:5] for j in byp[p_]}:
        if j == i or j in gone or len(sets[j]) > len(sets[i]) or qs[j]['id'] in keep_ids or qs[i]['k'] in RETIRED or 'osb' in (qs[i]['k'], qs[j]['k']): continue
        inter = len(sets[i] & sets[j])
        if inter / len(sets[i] | sets[j]) >= 0.75: gone.add(j)
dropped['near-duplicate'] = len(gone)
qs = [q for i, q in enumerate(qs) if i not in gone]
print('dropped:', dict(dropped))
# ---- daily schedule: which questions each day gets ----
# Days already played (and the next two) never change, so a refresh can't swap questions mid-day.
EPOCH = date(2026, 12, 21)                      # puzzle #1
today_n = (TODAY - EPOCH).days + 1
MIX = [('loc', 1), ('team', 2), ('col', 1), ('lg', 1), ('more', 1), ('feat', 1), ('now', 1), ('era', 2), ('season', 1), ('conn', 1)]  # 12 plays; this season is 1 of 12
ids = {q['id'] for q in qs}
bycat = defaultdict(list)
for q in qs:
    if q['k'] not in RETIRED: bycat['loc' if q['l'] else q['c']].append(q['id'])
old = {}
if SCHED and not os.path.exists(SCHED) and not os.environ.get('BREAKAWAY_FIRST_BUILD'): print('STOP: no schedule.json, so every locked day would be planned again:', SCHED); sys.exit(6)
if SCHED and os.path.exists(SCHED):
    try: old = json.load(open(SCHED))
    except Exception:
        if os.path.exists(SCHED) or not os.environ.get('BREAKAWAY_FIRST_BUILD'): print('STOP: schedule.json is missing or unreadable:', SCHED); sys.exit(6)
        old = {}
# BREAKAWAY_SEED (a secret in the repo's settings, once Andrew adds it before launch) mixes into the planner, so nobody can work out
# future drives by running this public build. Without it the plan is exactly what it was. Days already saved never change either way.
SEED_ = os.environ.get('BREAKAWAY_SEED', '').strip()
H = (lambda *a: int(hashlib.md5('|'.join(map(str, a)).encode()).hexdigest()[:8], 16)) if not SEED_ else \
    (lambda *a: int(hashlib.md5((SEED_ + '|' + '|'.join(map(str, a))).encode()).hexdigest()[:8], 16))
sched = {}
# a question whose wording changed keeps its place on locked days (e.g. "(1999 on)" became "(1980 on)")
canon = lambda i: re.sub(r'-?(19|20)\d\d-on|-?since-(1980|1999)|-?in-(1980|1999)-or-later', '', i.replace('-went-to-college-at-', '-went-to-').replace(':name-an-', ':name-a-'))[:60]
bycanon = defaultdict(list)
for i in ids: bycanon[canon(i)].append(i)
alias = {}
STATEF = os.path.join(os.path.dirname(os.path.abspath(SCHED)), 'state.json') if SCHED else None
try: STATE = json.load(open(STATEF)) if STATEF and os.path.exists(STATEF) else {}
except Exception: STATE = {}
SHOWN = set(STATE.get('shown', []))
for k, v in old.items():
    if int(k) > today_n + 2: continue
    for j, i in enumerate(v):
        if i in ids: continue
        grown = [x for x in ids if x.startswith(i)]  # a year label added to the end of the text
        if len(grown) == 1: alias[i] = grown[0]; v[j] = alias[i]
        elif len(bycanon.get(canon(i), [])) == 1:
            alias[i] = bycanon[canon(i)][0]; v[j] = alias[i]
lost = [(k, i) for k, v in old.items() if today_n <= int(k) <= today_n + 2 for i in v if i not in ids]
if lost and not os.environ.get('BREAKAWAY_ALLOW_PATCH'):
    # a question on today's or the next two days' drive vanished: something went wrong upstream, so stop and keep yesterday's site
    print('STOP: locked questions missing:', lost[:5]); sys.exit(3)
for k, v in old.items():  # locked days: keep every question that still exists; patch any that vanished from the same pool
    if int(k) > today_n + 2: continue
    keep = [i for i in v if i in ids]
    for i in v:
        if i in ids: continue
        pool = bycat.get('lg', [])  # a career-stat question is the safest stand-in
        spare = next((x for x in sorted(pool, key=lambda x: H(x, k)) if x not in keep), None)
        if spare: keep.insert(v.index(i), spare)
    if len(keep) == len(v): sched[k] = keep
last = {}
for k in sorted(sched, key=int):
    for i in sched[k]: last[i] = int(k)
# defense questions (sacks, interceptions, defensive positions) are the hardest for most fans: at most 2 per drive, never back to back
qtext = {q['id']: q['t'] for q in qs}
DEF = re.compile(r'sack|intercept|defens|defend|linebacker|forced|lineman|tackle|cornerback|safety|defensive back', re.I)  # 'defend' covers defender
isdef = lambda i: bool(DEF.search(qtext[i])) and 'offensive lineman' not in qtext[i] and not re.search(r'quarterback|threw|thrown|fewer interceptions', qtext[i])
TXT = lambda i: re.sub(r'\s*\((19|20)\d\d on\)', '', qtext[i])
lastt = {}   # wording -> (day, id): two different questions with the same wording shouldn't meet within 60 days
for k in sorted(sched, key=int):
    for i in sched[k]:
        if i in qtext: lastt[TXT(i)] = (int(k), i)
dupe60 = lambda i, n: (lambda v: v is not None and v[1] != i and n - v[0] <= 60)(lastt.get(TXT(i)))
MAXDEF = 2
# eras (Andrew, Dec 22): many players are younger, so each drive leans recent.
# old = before 1999: at most 2 a drive, never back to back, never in the first 2 plays.
# mid = only 1999 to 2015: about a third of a drive (3 or 4 of 12). Everything else is the last 10 seasons or open to any era.
YR = re.compile(r'\b(19[89]\d|20[0-2]\d)\b')
def era_of(i):
    t = qtext[i]
    if 'this season' in t: return 'new'
    if re.search(r'\((19|20)\d\d on\)', t) or 'since' in t: return 'open'
    y = [int(x) for x in YR.findall(t)]
    if re.search(r"\b19[89]0s\b|Oilers", t) and not [x for x in y if x >= 1999]: return 'old'
    if not y: return 'open'
    if max(y) <= 1998: return 'old'
    if max(y) <= 2015: return 'mid'
    return 'new'
isold = lambda i: era_of(i) == 'old'
MAXOLD, MIDLO, MIDHI = 2, 3, 4
_ans = {q['id']: frozenset(q['a']) for q in qs}
_shown_sets = [_ans[i] for i in SHOWN if i in _ans]
for q in qs:
    if q['id'] in SHOWN or q['id'] in keep_ids: continue
    a_ = _ans[q['id']]
    if any(len(a_ & b_) >= 0.8 * max(len(a_), len(b_)) for b_ in _shown_sets if abs(len(b_) - len(a_)) <= 0.25 * max(len(a_), 1)): SHOWN.add(q['id'])
NEWQ = {q['id'] for q in qs if q['k'] in ('awd',)}   # newly added sets that should reach drives soon, not wait behind hundreds of unused questions
# next season's first game: from 3 days before it, no 'this season' or this-year question is planned, because those change or empty out
# when the season turns over and a locked day would lose them (twenty-agent audit, season flip)
_nk = [r['gameday'] for r in csv.DictReader(open(f'{DL}/sched.csv', encoding='utf-8')) if r['season'] == str(CUR + 1) and r['game_type'] == 'REG' and r.get('gameday')]
NEXT_KICK = datetime.strptime(min(_nk), '%Y-%m-%d').date() if _nk else None
flip_near = lambda n: bool(NEXT_KICK) and date(2026, 12, 21) + timedelta(days=n - 1) >= NEXT_KICK - timedelta(days=3)
curdated = lambda i: str(CUR) in qtext.get(i, '')
def plan_day(n):
    pick, nd, no, nm = [], 0, 0, 0
    for c, k in MIX + [(('lg', 'feat', 'more')[n % 3], 1)]:   # the kick question takes turns: league, feat, more (118 league questions can't fill 2 a day)
        lastnew = max([last.get(j, -999) for j in NEWQ] or [-999])
        cand = sorted((i for i in bycat[c] if i not in pick and i not in SHOWN and not dupe60(i, n) and not (flip_near(n) and (c == 'now' or curdated(i)))),
                      key=lambda i: (n - last.get(i, -999) <= 60, 0 if i in NEWQ and last.get(i, -999) < 0 and n - lastnew >= 6 else 1, last.get(i, -999), H(i, n)))
        if c == 'now':  # no 'this season' question again within 60 days (Andrew's rule); after the unused ones, a recent season's unused question takes the slot
            alt = [i for i in bycat['season'] if i not in pick and i not in SHOWN and last.get(i, -999) < 0 and (max([int(x) for x in YR.findall(qtext[i])] or [0]) >= CUR - 2) and not (flip_near(n) and curdated(i))]
            cand = [i for i in cand if n - last.get(i, -999) > 60] + sorted(alt, key=lambda i: H(i, n))
        for i in cand:
            if k == 0: break
            e = era_of(i)
            if isdef(i) and nd >= MAXDEF: continue
            if e == 'old' and no >= MAXOLD: continue
            if e == 'mid' and nm >= MIDHI: continue
            pick.append(i); k -= 1; nd += isdef(i); no += e == 'old'; nm += e == 'mid'
    plays, reserve = pick[:-1], pick[-1]
    # too few 2000s to mid-2010s questions: swap in mid ones from the same category
    cat = {q['id']: ('loc' if q['l'] else q['c']) for q in qs if q['id'] in set(plays)}
    for j in sorted(range(len(plays)), key=lambda j: H('mid', plays[j], n)):
        if nm >= MIDLO: break
        if era_of(plays[j]) not in ('new', 'open'): continue
        c = cat[plays[j]]
        if c == 'loc': continue  # the one Lions question stays as picked
        alt = next((i for i in sorted(bycat[c], key=lambda i: (last.get(i, -999), H(i, n, 'm')))
                    if i not in plays and i != reserve and era_of(i) == 'mid' and (not isdef(i) or isdef(plays[j])) and i not in SHOWN and not dupe60(i, n) and n - last.get(i, -999) > 60), None)  # the swap keeps practice questions and repeats out too
        if alt: plays[j] = alt; nm += 1
    def faults(o):
        return sum((j < 2 and isold(o[j])) + (j > 0 and isold(o[j]) and isold(o[j - 1])) + (j > 0 and isdef(o[j]) and isdef(o[j - 1])) for j in range(len(o)))
    # no two defense questions or two old ones back to back, and no old one in the first 2 plays: try orders until one fits
    best = None
    for t_ in range(400):
        o = sorted(plays, key=lambda i: H('order', i, n, t_))
        f_ = faults(o)
        if best is None or f_ < best[0]: best = (f_, o)
        if f_ == 0: break
    plays = best[1]
    return plays + [reserve]
for n in range(max(1, today_n - 1), today_n + 61):
    if str(n) in sched: continue
    sched[str(n)] = plan_day(n)
    for i in sched[str(n)]: last[i] = n; lastt[TXT(i)] = (n, i)
REPLAN = int(os.environ.get('BREAKAWAY_REPLAN_FROM') or 0)  # one-off: re-plan days from this number on (only days nobody has started)
if REPLAN:
    for k in [k for k in sched if int(k) >= max(REPLAN, today_n + 3)]: del sched[k]   # never tomorrow or the day after: those are locked
    last = {}; lastt.clear()   # rebuild both from the kept days, so the first pass's plan can't hide a repeat
    for k in sorted(sched, key=int):
        for i in sched[k]:
            last[i] = int(k)
            if i in qtext: lastt[TXT(i)] = (int(k), i)
    for n in range(max(REPLAN, today_n + 3), today_n + 61):
        sched[str(n)] = plan_day(n)
        for i in sched[str(n)]: last[i] = n; lastt[TXT(i)] = (n, i)
# spoilers: the saved schedule (in the public repo) keeps only days through the day after tomorrow, the ones that are locked.
# Later days are planned again each night from the same rules, so nothing ahead of that is written anywhere public.
SAVE_TO = today_n + 2
if SCHED: json.dump({k: v for k, v in sched.items() if int(k) <= SAVE_TO}, open(SCHED, 'w'), separators=(',', ':'))
era = Counter()
for q in qs:
    t = q['t']; yrs_ = [int(x) for x in re.findall(r'\b(19[89]\d|20[0-2]\d)\b', t)]
    if q['c'] == 'now': era['this season'] += 1
    elif yrs_ and max(yrs_) <= 1998 and '(1980 on)' not in t: era['1980 to 1998'] += 1
    elif yrs_ and '(1980 on)' not in t and '(1999 on)' not in t and 'since' not in t: era['one season or decade, 1999 on'] += 1
    else: era['all eras'] += 1
print('era balance:', dict(era))
print('missing names audit:', dict(NF_LOG), '| questions', len(NF_ADD), '| name differs:', len(NF_BAD), NF_BAD[:30])
print('typed answer fixes:', dict(FIX_DONE), '| official totals not matched:', sorted(set(OFFICIAL) - OFF_USED)[:8])
# ---- names: the page's aliases must point at book names, and an alias key must never be a book name (Jimbo Covert) ----
def pnorm(x):  # the page's norm()
    x = unicodedata.normalize('NFD', str(x)); x = ''.join(c for c in x if not unicodedata.combining(c)).lower()
    x = re.sub(r"[.'’`]", '', x); x = re.sub('[^a-z0-9]+', ' ', x).strip(); x = re.sub(r'\bsaint ', 'st ', x)
    out, run = [], ''
    for w in x.split():
        if w in ('jr', 'sr', 'ii', 'iii', 'iv', 'v') and (out or run): continue
        if len(w) == 1: run += w; continue
        if run: out.append(run); run = ''
        out.append(w)
    if run: out.append(run)
    return ' '.join(out)
# clean names the files write oddly (twenty-agent audit): "Kenneth Murray, Jr.", "Corey Griffin?"
for p_ in pids:
    n_ = names.get(p_, '')
    c_ = re.sub(r',\s*(Jr\.?|Sr\.?|II|III|IV)$', r' \1', n_).replace('?', '').strip()
    if c_ != n_: names[p_] = c_
book = [names[p] for p in pids]; bookn = {pnorm(n) for n in book}; bookset = set(book)
# generation tags for same-name players, so a typed Jr., II or Sr. picks the right man (Michael Pittman Jr., Marvin Jones Jr., Steve Smith Sr.)
GEN_FIX = {'00-0036252': 'jr', '00-0013013': 'sr', '00-0029293': 'jr', '00-0008819': 'sr', '00-0020337': 'sr'}
SUFTAG = {'jr': 'jr', 'jr.': 'jr', 'ii': 'jr', 'iii': 'jr', 'iv': 'jr', 'sr': 'sr', 'sr.': 'sr'}
def gtag(p_):
    if p_ in GEN_FIX: return GEN_FIX[p_]
    for n_ in [names.get(p_, ''), players.get(p_, {}).get('suffix', '')] + sorted(rosternames.get(p_, ())):
        w_ = (n_.split() or [''])[-1].lower()
        if w_ in SUFTAG: return SUFTAG[w_]
    return ''
GEN = {}
_grp = defaultdict(list)
for i_, p_ in enumerate(pids): _grp[pnorm(names[p_])].append((i_, p_))
for k_, mem in _grp.items():
    if len(mem) < 2: continue
    tags = {i_: gtag(p_) for i_, p_ in mem}
    if any(t_ == 'jr' for t_ in tags.values()):   # the untagged older man of a father/son pair is the Sr.
        bd = lambda p_: (players.get(p_, {}).get('birth_date') or '9999')
        young = min(bd(p_) for i_, p_ in mem if tags[i_] == 'jr')
        for i_, p_ in mem:
            if not tags[i_] and bd(p_) < young: tags[i_] = 'sr'
    for i_, t_ in tags.items():
        if t_: GEN[i_] = t_
HTML = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'index.html')
if os.path.exists(HTML):
    h_ = open(HTML, encoding='utf-8').read()
    m_ = re.search(r"const ALIAS=\{(.*?)\};", h_, re.S)
    pal = dict(re.findall(r"'([^']+)':'([^']+)'", m_.group(1))) if m_ else {}
    bad_ = [(k, v) for k, v in pal.items() if v not in bookset] + [(k, 'is a book name') for k in pal if k in bookn]
    if bad_ and not os.environ.get('BREAKAWAY_ALLOW_ALIAS'): print('STOP: page aliases point nowhere or shadow a player:', bad_[:6]); sys.exit(4)
else: pal = {}
# other names the same player goes by (roster full name, players.csv football name), for the page to accept
genal = {}; clash = set()
inbook = set(pids)
for g, r in players.items():
    if g not in inbook: continue
    for alt in {r.get('football_name', '') + ' ' + r.get('last_name', ''), r.get('common_first_name', '') + ' ' + r.get('last_name', '')} | rosternames.get(g, set()):
        k = pnorm(alt)
        if not k or ' ' not in k or k == pnorm(names[g]) or k in bookn or k in pal: continue
        if k in genal and genal[k] != names[g]: clash.add(k)
        genal[k] = names[g]
for k in clash: genal.pop(k, None)
# nicknames point at players, not name strings (twenty-agent audit): CJ2K never scores another Chris Johnson, LT and Fitz resolve within the question
_ix = defaultdict(list)
for i_, p_ in enumerate(pids): _ix[names[p_]].append(i_)
PIN_NAMES = {'cj2k': ['Chris Johnson'], 'ab': ['Antonio Brown'], 'lt': ['Lawrence Taylor', 'LaDainian Tomlinson'], 'fitz': ['Larry Fitzgerald', 'Ryan Fitzpatrick'],
    'the freak': ['Jevon Kearse', 'Randy Moss'], 'freak': ['Jevon Kearse', 'Randy Moss'], 'super freak': ['Randy Moss'], 'edge': ['Edgerrin James'],
    'coach prime': ['Deion Sanders'], 'beastmode': ['Marshawn Lynch'], 'ocho cinco': ['Chad Johnson'], 'refrigerator': ['William Perry'], 'the refrigerator': ['William Perry'],
    'minister of defense': ['Reggie White'], 'the minister of defense': ['Reggie White'], 'white shoes': ['Billy Johnson'], 'white shoes johnson': ['Billy Johnson'],
    'air mcnair': ['Steve McNair'], 'the sheriff': ['Peyton Manning'], 'tom terrific': ['Tom Brady'], 'a rod': ['Aaron Rodgers'], 'arod': ['Aaron Rodgers'],
    'big snack': ['Dexter Lawrence'], 'captain kirk': ['Kirk Cousins'], 'dangeruss': ['Russell Wilson'], 'mr unlimited': ['Russell Wilson'], 'action jackson': ['Lamar Jackson'],
    'johnny football': ['Johnny Manziel'], 'teddy two gloves': ['Teddy Bridgewater'], 'kaep': ['Colin Kaepernick'], 'moose': ['Daryl Johnston'], 'sweet feet': ['Dexter McCluster'],
    'pacman': ['Adam Jones'], 'pacman jones': ['Adam Jones'], 'muscle hamster': ['Doug Martin'], 'bam bam kam': ['Kam Chancellor'], 'revis island': ['Darrelle Revis'],
    't sizzle': ['Terrell Suggs'], 'tsizzle': ['Terrell Suggs'], 'big play slay': ['Darius Slay'], 'weapon x': ['Brian Dawkins'], 'ickey': ['Ickey Woods'],
    'babytron': ['Kenny Golladay'], 'breesus': ['Drew Brees'], 'riggo': ['John Riggins'], 'the diesel': ['John Riggins'], 'jaws': ['Ron Jaworski'], 'super duper': ['Mark Duper'],
    'slash': ['Kordell Stewart'], 'd jax': ['DeSean Jackson'], 'sjax': ['Steven Jackson'], 's jax': ['Steven Jackson'], 'peanut tillman': ['Charles Tillman'],
    'joey b': ['Joe Burrow'], 'joe shiesty': ['Joe Burrow'], 'iron mike': ['Mike Webster'], 'odb': ['Odell Beckham Jr.'], 'beanie wells': ['Chris Wells'], 'tiki': ['Tiki Barber'],
    'gus the bus': ['Gus Edwards'], 'quadzilla': ['AJ Dillon'], 'hock': ['T.J. Hockenson'], 'dak': ['Dak Prescott'], 'shaq barrett': ['Shaquil Barrett'], 'plax': ['Plaxico Burress'],
    'the hitman': ['Hines Ward'], 'sack daddy': ['Michael Strahan'], 'mighty mouse': ['Darren Sproles'], 'mr irrelevant': ['Brock Purdy'], 'the human joystick': ['Barry Sanders'],
    'sanchize': ['Mark Sanchez'], 'the sanchize': ['Mark Sanchez'], 'jpp': ['Jason Pierre-Paul'], 'housh': ['T.J. Houshmandzadeh'], 'fast willie parker': ['Willie Parker'],
    'fast willie': ['Willie Parker'], 'nathaniel dell': ['Tank Dell'], 't jack': ['Tarvaris Jackson'], 'tjack': ['Tarvaris Jackson'], 'duck hodges': ['Devlin Hodges'],
    'shaq leonard': ['Shaquille Leonard'], 'tet mcmillan': ['Tetairoa McMillan'], 'femi oladejo': ['Oluwafemi Oladejo'], 'kevin concepcion': ['KC Concepcion'],
    'jayson oweh': ['Odafe Oweh'], 'all day': ['Adrian Peterson'], 'the jet': ['Chris Johnson'], 'mondre': ['Rhamondre Stevenson'], 'eq st brown': ['Equanimeous St. Brown']}
FORMER = {'josh allen': ['Josh Hines-Allen']}   # a name a player used before (the Jaguars' Josh Allen until 2024): counts where the better-known namesake isn't an answer
PIN, FORM = {}, {}
for k_, ns_ in PIN_NAMES.items():
    kk = pnorm(k_)
    if kk in bookn: print('pin skipped, a book name:', k_); continue
    ix_ = [_ix[n_][0] for n_ in ns_ if _ix.get(n_)]
    if ix_: PIN[kk] = ix_
    else: print('pin target missing:', k_, ns_)
for k_, v_ in pal.items():   # page aliases whose name has namesakes: pin the best-known one
    if len(_ix.get(v_, [])) > 1 and pnorm(k_) not in PIN: PIN[pnorm(k_)] = [_ix[v_][0]]
for g, r in players.items():   # roster aliases whose name has namesakes: pin that player (Ced Wilson is the son)
    if g not in inbook: continue
    for k_ in [k_ for k_, v_ in genal.items() if v_ == names[g] and len(_ix.get(v_, [])) > 1]:
        if pnorm(names[g]) != k_: PIN.setdefault(k_, [pids.index(g)] if g in idx else []); genal.pop(k_, None)
PIN = {k_: v_ for k_, v_ in PIN.items() if v_}
for k_, ns_ in FORMER.items(): FORM[pnorm(k_)] = [_ix[n_][0] for n_ in ns_ if _ix.get(n_)]
# usual names the missing-names audit found refused (KGB, Robbie Anderson, Marion Barber III): they count like an old name, never over a namesake who is an answer
_nsf = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'verify', 'names_spell.csv')
if os.path.exists(_nsf):
    for r in csv.DictReader(open(_nsf, encoding='utf-8')):
        p_ = r['game_id'] if r['game_id'] in idx else r['player_id']
        if p_ not in idx: print('spelling: no id for', r['typed']); continue
        k_ = pnorm(r['typed']); FORM.setdefault(k_, [])
        if idx[p_] not in FORM[k_]: FORM[k_].append(idx[p_])
        if k_ in PIN and idx[p_] not in PIN[k_]: PIN[k_].append(idx[p_])   # a pinned nickname (Rod Williams) also takes the man it belongs to
print('other-name aliases from rosters:', len(genal), '| pinned nicknames:', len(PIN))
# wording fixes on the text only, so question ids (and locked days) stay as they are (twenty-agent audit, labels)
def relabel(t):
    t = re.sub(r'on the (\d{4}) Washington$', r'on the \1 Washington team', t)
    t = re.sub(r'wore a number in the (\d)0s', lambda m_: f'wore a number from {m_.group(1)}0 to {m_.group(1)}9', t)
    if 'Texans' in t:
        t = t.replace('from 1999 to 2009', 'from 2002 to 2009').replace('from 2000 to 2009', 'from 2002 to 2009').replace('Texans (1999 on)', 'Texans (2002 on)')
    if 'Browns' in t: t = t.replace('from 1990 to 1998', 'from 1990 to 1995')
    if 'Ravens' in t: t = t.replace('from 1990 to 1998', 'from 1996 to 1998')
    if 'Jaguars' in t or 'Panthers' in t: t = t.replace('from 1990 to 1998', 'from 1995 to 1998')
    t = re.sub(r'college at Mississippi\b(?! State)', 'college at Ole Miss', t)
    t = t.replace('in a season (300+ attempts) (1999 on)', 'in a season, 300+ attempts (1999 on)')
    return t
for q in qs:
    if q['id'] not in keep_ids: q['t'] = relabel(q['t'])   # today's and the next two days' questions read as they did
out = dict(v=2, built=TODAY.isoformat(), season=CUR, src='nflverse (CC BY 4.0); contracts from Over The Cap via nflverse', yrs=[1999, CUR],
           names=[names[p] for p in pids], qs=qs, sched=sched, alias=alias)
# every renamed id from every build, so a drive saved before a rename still opens (followed to the newest id)
ALIAS_ALL = dict(STATE.get('alias', {})); ALIAS_ALL.update(alias)
for k_ in list(ALIAS_ALL):
    v_, hop = ALIAS_ALL[k_], 0
    while v_ in ALIAS_ALL and ALIAS_ALL[v_] != v_ and hop < 10: v_ = ALIAS_ALL[v_]; hop += 1
    ALIAS_ALL[k_] = v_
out['alias'] = ALIAS_ALL
json.dump(out, open(OUT, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
# split files for the page: phones load the names, today's 13 questions, and a practice pack, not all 5,000+
SITE = os.environ.get('BREAKAWAY_SITE')
if SITE:
    os.makedirs(f'{SITE}/days', exist_ok=True)
    dump = lambda obj, fp: json.dump(obj, open(fp, 'w', encoding='utf-8'), separators=(',', ':'), ensure_ascii=False)
    dump(out['names'], f'{SITE}/names.json')
    import hashlib
    BID = hashlib.sha1('\n'.join(out['names']).encode()).hexdigest()[:10]  # answers are positions in names.json, so every file says which names list it goes with
    qm = {q['id']: q for q in qs}
    PUB_TO = today_n + 2   # day files only through the day after tomorrow: the page keeps working through one failed nightly run
    for k, ids_ in sched.items():
        if int(k) <= PUB_TO: dump({'n': int(k), 'b': BID, 'qs': [qm[i] for i in ids_ if i in qm]}, f'{SITE}/days/{k}.json')
    rnd = random.Random(2026)  # a steady practice set: questions shown once stay in practice and never join a daily drive
    on_sched = {i for v in sched.values() for i in v}
    pack = [q for q in qs if q['c'] != 'now' and q['id'] not in on_sched and q['k'] not in RETIRED]; rnd.shuffle(pack)
    pack.sort(key=lambda q: q['id'] not in SHOWN)
    dump({'b': BID, 'qs': pack[:300]}, f'{SITE}/practice.json')
    # themed practice packs (40 questions each), leaving out anything on the schedule so practice never spoils a daily drive
    os.makedirs(f'{SITE}/packs', exist_ok=True)
    on_sched = {i for v in sched.values() for i in v}
    old_era = lambda q: (lambda ys: bool(ys) and max(ys) <= 1998 and '(1980 on)' not in q['t'])([int(x) for x in re.findall(r'\b(19[89]\d|20[0-2]\d)\b', q['t'])])
    GAMEK = ('g', 'vs', 'mnf', 'tg', 'xm', 'sb')
    PACKS = [('lions', 'Lions', lambda q: q['l']),
             ('old', 'Old school (1980 to 1998)', old_era),
             ('conn', 'Quarterback connections', lambda q: q['c'] == 'conn'),
             ('col', 'College', lambda q: q['c'] == 'col'),
             ('season', 'Team seasons', lambda q: q['c'] == 'season'),
             ('games', 'Big games', lambda q: q['k'].startswith(GAMEK) and q['c'] != 'now')]
    packs = []
    for k, name, fit in PACKS:
        pool = [q for q in qs if fit(q) and q['id'] not in on_sched and q['k'] not in RETIRED]; rnd.shuffle(pool); pool.sort(key=lambda q: q['id'] not in SHOWN)
        if len(pool) >= 13:
            dump({'k': k, 'b': BID, 'name': name, 'qs': pool[:40]}, f'{SITE}/packs/{k}.json'); packs.append({'k': k, 'name': name, 'n': min(40, len(pool))})
    dump({'v': 3, 'b': BID, 'al': dict(sorted(genal.items())), 'gen': dict(sorted(GEN.items())), 'pin': dict(sorted(PIN.items())), 'former': FORM, 'built': TODAY.isoformat(), 'season': CUR, 'src': out['src'], 'alias': ALIAS_ALL, 'questions': len(qs), 'names': len(out['names']),
          'days': sorted(int(k) for k in sched if int(k) <= PUB_TO), 'packs': packs}, f'{SITE}/meta.json')
    print('site files:', sum(1 for k in sched if int(k) <= PUB_TO) + 3 + len(packs), 'packs:', [p_['k'] for p_ in packs])
    SHOWN |= {q['id'] for q in pack[:300]}
    for p_ in packs: SHOWN |= {q['id'] for q in json.load(open(f"{SITE}/packs/{p_['k']}.json"))['qs']}
if STATEF:
    json.dump({'shown': sorted(SHOWN), 'alias': ALIAS_ALL}, open(STATEF, 'w'), separators=(',', ':'))
from collections import Counter
print('players', len(pids), 'questions', len(qs), Counter(q['k'] for q in qs))
sz = sorted(len(q['a']) for q in qs); print('sizes min/med/max', sz[0], sz[len(sz)//2], sz[-1])
print(Counter(q['c'] for q in qs), 'local', sum(1 for q in qs if q['l']))
for q in qs:
    if q['c'] in ('more','now') and not q['tm']: print(q['t'], len(q['a']), [out['names'][i] for i in q['a'][:3]], [out['names'][i] for i in q['a'][-2:]])
for q in []:
    if q['tm'] == 'Lions' or q['k'] in ('l4kp','col') and q['l']:
        print(q['t'], len(q['a']), [out['names'][i] for i in q['a'][:5]], '...', [out['names'][i] for i in q['a'][-3:]])
