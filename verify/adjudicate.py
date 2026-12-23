import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import sys,csv,json,collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from pbp_load import load; from common import *
R=load()
def f(x):
    try: return float(x)
    except: return 0.0
pb=collections.defaultdict(collections.Counter)
for r in R:
    if r['season_type']=='REG':
        c=pb[(r['season'],r['pid'])]
        for k in ('pyd','ryd','recyd','rec','rectd','rtd','di','sk','ff','fgm','dtd'): c[k]+=r[k]
        c['fglong']=max(c['fglong'],r['fglong'])
def seas(dirn):
    d=collections.defaultdict(collections.Counter)
    for y in range(1999,2027):
        try: rd=csv.DictReader(open(f'{dirn}/reg_{y}.csv'))
        except FileNotFoundError: continue
        for r in rd:
            c=d[(y,r['player_id'])]
            c['pyd']+=f(r['passing_yards']);c['ryd']+=f(r['rushing_yards']);c['recyd']+=f(r['receiving_yards']);c['rec']+=f(r['receptions']);c['rectd']+=f(r['receiving_tds']);c['rtd']+=f(r['rushing_tds'])
            c['di']+=f(r['def_interceptions']);c['sk']+=f(r['def_sacks']);c['ff']+=f(r['def_fumbles_forced']);c['fgm']+=f(r['fg_made']);c['fglong']=max(c['fglong'],f(r['fg_long']));c['dtd']+=f(r['def_tds'])
    return d
CUR=seas(f'{H}/w'); LEG=seas(f'{H}/w2')
KS={'sk':['l10s','x12s','x15s','e10s','xdl10','xlb10','y8s','t8s','tllsk','k100s','klb50','k3x10s','xdb3s'],'di':['l6i','y4i','e5i','x8i','k35i','lldi','x6idt','xlb3i'],
    'ff':['l4ff','x5ff','k25ff'],'ryd':['l15r','y1kr','k5x1kr','lqbr','l1kr','x12r'],'recyd':['l14w','x13w','x1kw10','l1kw','tllrec'],'rec':['l100c','x110c'],'rectd':['l10r'],'pyd':['l4kp','x45p'],'fgm':['l30fg','x35fg','k300fg','xk140'],'fglong':['x55fg','x60fg','l50fg']}
K2S={k:s for s,ks in KS.items() for k in ks}
d=json.load(open(f'{H}/check/diff_legacy.json'))
for i,v in d.items():
    base=v['k'].rstrip('0123456789'); st=K2S.get(v['k']) or K2S.get(base)
    if not st: continue
    print(v['t'])
    for tag,lst in (('GAME',v['extra']),('LEG',v['missing'])):
        for p in lst:
            g=canon(p); ys=sorted({y for (y,q) in list(CUR)+list(LEG)+list(pb) if q==g})
            vals=[(y,CUR[(y,g)][st],LEG[(y,g)][st],pb[(y,g)][st]) for y in ys]
            vals=[x for x in vals if max(x[1:])>0]
            print(f'  {tag} {nm(g)} [{st}] season cur/legacy/pbp:', ' '.join(f'{y}:{a:g}/{b:g}/{c:g}' for y,a,b,c in vals)[:400])
