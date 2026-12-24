#!/bin/bash
# lines "SEASON<TAB>TEAM<TAB>Name, Name, ..." (or "SEASON<TAB>TEAM<TAB>NONE") -> one round
cd "$(dirname "$0")"
python3 -c "
import sys
for l in sys.stdin:
    p=l.rstrip('\n').split('\t')
    if len(p)<3: continue
    if p[2].strip().upper()=='NONE': open('nolist.tsv','a').write(p[0]+'\t'+p[1]+'\n'); continue
    for n in p[2].split(','):
        if n.strip(): print(p[0]+'\t'+p[1]+'\t'+n.strip()+' | IR')
" | bash round.sh
