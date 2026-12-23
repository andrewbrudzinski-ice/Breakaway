import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import csv, glob, collections
def load(H=HCH+''):
    rows = []
    for fn in sorted(glob.glob(f'{H}/pbpx/x*.csv')):
        for r in csv.DictReader(open(fn)):
            for k in list(r)[10:]: r[k] = float(r[k])
            r['season'] = int(r['season']); rows.append(r)
    return rows
