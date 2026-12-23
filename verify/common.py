import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import csv, json, os
H = HCH
P = {r['gsis_id']: r for r in csv.DictReader(open(f'{H}/w/players.csv', encoding='utf-8'))}
PFR2G = {r['pfr_id']: g for g, r in P.items() if r.get('pfr_id')}
def canon(pid):
    if pid.startswith('X:00-'): return pid[2:]
    if pid.startswith('X:') and pid[2:] in PFR2G: return PFR2G[pid[2:]]
    return pid
def nm(pid):
    r = P.get(canon(pid)); return r['display_name'] if r else pid
