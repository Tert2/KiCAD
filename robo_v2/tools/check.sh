cd /tmp/claude-1000/s/582444929910/scratchpad
python3 gen.py "$@" || exit 1
cp /home/terraria/github_data/KiCAD/robo/robo.kicad_pro out/ 2>/dev/null
(kicad-cli sch erc --format json --severity-all -o erc.json out/robo.kicad_sch > e.log 2>&1) &
(kicad-cli sch export netlist -o new.net out/robo.kicad_sch > n.log 2>&1) &
(kicad-cli sch export pdf -o new.pdf out/robo.kicad_sch > p.log 2>&1 && pdftoppm -r 130 -png new.pdf new) &
wait
python3 - <<'P'
import json
from collections import Counter
from net import parse,g,v
d=json.load(open('erc.json'));c=Counter()
for s in d['sheets']:
    for x in s['violations']:c[(x['severity'],x['type'])]+=1;print('  ',x['type'],[i['description'][:80] for i in x['items']][:2])
print('ERC',sum(c.values()),dict(c))
got={(v(q,'ref'),v(q,'pin')):v(n,'name').lstrip('/') for n in g(g(parse(open('new.net').read()),'nets')[0],'net') for q in g(n,'node')}
spec=json.load(open('spec.json'))['spec'];bad=tot=0
for ref,ps in spec.items():
    for p,n in ps.items():
        for pp in p.strip('[]').split(','):
            tot+=1;a=got.pop((ref,pp),None)
            if (n is None and a and not a.startswith('unconnected')) or (n is not None and a!=n):bad+=1;print('MISMATCH',ref,pp,n,a)
print('pins checked',tot,'mismatch',bad,'extra',[k for k in got if not k[0].startswith('#')])
P
