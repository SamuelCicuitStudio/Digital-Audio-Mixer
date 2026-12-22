# SPDX-License-Identifier: MIT
"""Screen interchangeable cable bodies and knob access using the live port axes.
These are removable test gauges, not connector specifications.
"""
from pathlib import Path
import csv
import math

HERE = (Path(__file__).resolve().parents[2] / "mechanical")

from itertools import combinations

USB = ('COMPUTER', 'USB-C')
GAUGES = {'PHONES':16, 'LEVEL':24, 'NETWORK':26, 'RF':12,
          'MAIN-L':24, 'MAIN-R':24, **{f'F{i:02}':24 for i in range(1,13)}}

def study(rows, width=18, height=12):
    """Minimum projected edge gaps for simultaneous, straight insertion.

    The horizontal USB housings are rectangles. All other gauges are discs.
    LEVEL includes a finger sweep extending 6 mm beyond the 12 mm knob.
    """
    point = {p['key']:(float(p['X']),float(p['Y'])) for p in rows
             if p['datum']=='panel axis' and p['faces']=='-D'}
    assert set(USB) | GAUGES.keys() <= point.keys()
    def gap(a,b):
        dx,dy = map(abs,(u-v for u,v in zip(point[a],point[b])))
        if a in USB and b in USB:
            return max(dx-width,dy-height)
        if a in USB or b in USB:
            r=GAUGES[b if a in USB else a]/2
            return math.hypot(max(0, dx-width/2),max(0, dy-height/2))-r
        return math.hypot(dx,dy)-(GAUGES[a]+GAUGES[b])/2
    pairs = {f'{a}/{b}':round(gap(a,b),3) for a,b in combinations([*USB,*GAUGES],2)}
    return dict(width=width,height=height,diameters=GAUGES,gaps=pairs,
                pair=pairs['COMPUTER/USB-C'],
                grip=min(pairs[f'{a}/LEVEL'] for a in USB),
                phones=pairs['PHONES/LEVEL'], minimum=min(pairs.values()))

def screen():
    with (HERE/'tables/board-connectors.csv').open(encoding='utf8') as f:
        rows=list(csv.DictReader(f))
    print('W x H    USB pair   USB-grip  PHONES-grip   worst gap (mm)')
    for wh in [(14,9),(16,10),(18,12),(20,14),(22,14)]:
        m=study(rows,*wh)
        print('%2d x %2d '%wh,' '.join(f'{m[k]:10.2f}' for k in ('pair','grip','phones','minimum')))
    m=study(rows)
    assert m['minimum']>=1 and m['grip']>=2 and m['pair']>=3, m
    # Use the production candidate's axes even in the interference tests.
    # Width and height must independently detect collisions.
    wide=study(rows,22,14)
    tall=study(rows,18,18)
    assert wide['pair']==-.5 and wide['grip']>0, wide
    assert tall['pair']==m['pair'] and tall['grip']==-.82, tall

if __name__=='__main__':
    screen()
