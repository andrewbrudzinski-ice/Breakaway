import os, sys
HCH = os.environ.get('HC_HOME', '/tmp/hc-verify')   # work folder made by run_checks.sh

import sys,json,collections; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from common import *
a=json.load(open(sys.argv[1]));b=json.load(open(sys.argv[2]))
pa=json.load(open(sys.argv[3]))['pids'];pb=json.load(open(sys.argv[4]))['pids']
A={q['id']:q for q in a['qs']};Bq={q['id']:q for q in b['qs']}
print('ids only in game', len(set(A)-set(Bq)), 'only in other', len(set(Bq)-set(A)))
out={}
for i,q in sorted(A.items(), key=lambda x:x[1]['k']):
    if i not in Bq: continue
    sa={canon(pa[x]) for x in q['a']}; sb={canon(pb[x]) for x in Bq[i]['a']}
    if sa!=sb: out[i]={'t':q['t'],'k':q['k'],'extra':sorted(sa-sb),'missing':sorted(sb-sa)}
json.dump(out,open(sys.argv[5],'w'))
c=collections.Counter(v['k'] for v in out.values()); print(len(out),'questions differ'); print(c.most_common())
for i,v in out.items():
    print(v['k'],'|',v['t'])
    if v['extra']: print('   game only:', ', '.join(nm(p) for p in v['extra'])[:500])
    if v['missing']: print('   pbp only:', ', '.join(nm(p) for p in v['missing'])[:500])
