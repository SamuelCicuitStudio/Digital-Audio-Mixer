# SPDX-License-Identifier: MIT
"""Cross-probe the two SEARAY pairs from the component side of each board.

Part drawings identify A1 and F1. Land drawings specify each component-side
pattern and the two -A registration holes. All calculations are in mm.
"""
import csv
from math import hypot, isclose
from pathlib import Path

HERE = (Path(__file__).resolve().parents[3] / "hardware/controller")
MECH = HERE.parents[1] / 'mechanical'
PARTS = {'MAIN': 'SEAF-50-05.0-L-06-2-A-K-TR',
         'CORE': 'SEAM-50-03.0-L-06-2-A-K-TR'}


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as src:
        return list(csv.DictReader(src))


def pattern(board):
    """Mounted component view, front edge down. Turn the SEAM print 180°."""
    assert board in PARTS
    socket = board == 'MAIN'
    # The Samtec SEAF print has A1 bottom right, the SEAM print top
    # right. Rotate the complete SEAM pattern (including both posts)
    # before reflecting the underside into the common plan view.
    turn = 1 if socket else -1
    for row, letter in enumerate('ABCDEF'):
        for column in range(1, 51):
            x = (25.5-column)*1.27
            y = ((2.5-row) if socket else (row-2.5))*1.27
            yield letter+str(column), round(turn*x, 3), round(turn*y, 3), .635
    yield 'NPTH1', turn*(-33.54 if socket else 33.54), 0., 1.27
    yield 'NPTH2', turn*(33.54 if socket else -33.54), turn*(3.05 if socket else 3.048), 1.27


def installed(board, axis, outline):
    # Board editor origin at the back left of each blank. +Y points forwards.
    # The component-side drawing of the underside is reflected exactly once.
    for pad, x, y, dia in pattern(board):
        u = float(axis['u']) + (x if board == 'MAIN' else -x)
        v = float(outline['v_mm']) - float(axis['v']) + y
        X, D = float(outline['X0'])+u, float(outline['D1'])-v
        assert isclose(X, float(axis['X'])+(x if board == 'MAIN' else -x))
        assert isclose(D, float(axis['D'])-y)
        assert min(u, v, float(outline['u_mm'])-u, float(outline['v_mm'])-v) > dia/2
        yield pad, (round(X, 3), round(D, 3), dia)


def check(contacts):
    sizes = {b['id']:b for b in read(MECH/'tables/board-sizes.csv')}
    axes = {(a['board'], a['key']):a for a in read(MECH/'tables/board-connectors.csv')}
    boxes = read(MECH/'tables/part-bounds.csv')
    mounts = read(MECH/'tables/board-mounts.csv')
    assert len(contacts) == 600
    for n in (1, 2):
        key = 'ARRAY'+str(n)
        pair = ('J30'+str(n), 'J40'+str(n))
        rows = [r for r in contacts if (r['MAIN'], r['CORE']) == pair]
        assert len(rows) == 300
        signals = {r['site']:r['signal'] for r in rows}
        positions = {}
        for board, ref in zip(('MAIN','CORE'), pair):
            axis = axes[board, key]
            assert axis['part'] == PARTS[board] and axis['retention'].startswith(ref+'.')
            assert axis['faces'] == ('+Y' if board == 'MAIN' else '-Y')
            positions[board] = pads = dict(installed(board, axis, sizes[board]))
            assert len(pads) == len(set(pads.values())) == 302
            assert set(pads) == set(signals) | {'NPTH1', 'NPTH2'}
            # Independently anchor all four corners to the case datums.
            front = (75.075, 95.075)[n-1]
            for row, depth in [('A',front), ('F', front+6.35)]:
                for col, X in [('1',178.615), ('50',116.385)]:
                    assert pads[row+col][:2] == (X,round(depth,3)), (ref,row,col)
            # Pin holes go through both faces. Check even the components
            # mounted on the face opposite the connector.
            for hole in ('NPTH1', 'NPTH2'):
                x,d,dia = pads[hole]
                for b in boxes:
                    if b['group'] not in {'part','package'} or not b['name'].startswith(board+'_'):
                        continue
                    if b['name'].startswith(board+'_'+key+'_'):
                        continue
                    dx = max(float(b['x_min'])-x, x-float(b['x_max']), 0.)
                    dd = max(float(b['d_min'])-d, d-float(b['d_max']), 0.)
                    assert hypot(dx,dd) > dia/2, (ref,hole,b['name'])
                for m in mounts:
                    if m['owner'] == board:
                        assert hypot(float(m['X'])-x,float(m['D'])-d) > (dia+float(m['diameter_mm']))/2
        assert isclose(float(axes['CORE', key]['Y'])-float(axes['MAIN', key]['Y']), 8.)
        for site in signals:
            assert positions['CORE'][site] == positions['MAIN'][site], (key, site)
        # Unlike the contacts, the locating pins do not mate across boards.
        # Verify independent case datums so mirroring both hole pairs or
        # leaving a peg behind when turning a connector cannot pass.
        depth = (78.25, 98.25)[n-1]
        assert positions['MAIN']['NPTH1'] == (113.96, depth, 1.27)
        assert positions['MAIN']['NPTH2'] == (181.04, round(depth-3.05, 3), 1.27)
        assert positions['CORE']['NPTH1'] == (181.04, depth, 1.27)
        assert positions['CORE']['NPTH2'] == (113.96, round(depth+3.048, 3), 1.27)
    print('Matched 600 nominal contact positions and checked eight alignment holes.')


if __name__ == '__main__':
    check(read(HERE/'contacts.csv'))
