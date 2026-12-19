"""0x5CEA70 CInfinity::GetPointsOctant0 -- Bresenham line-point walker
(used by the fog-of-war edge build).  pPoints[0] = start, then while
nDx > 10 step x by nXDirection and y by the error term; every 10th step
(counter seeded 9) stores a jittered point (x + rand()%10, y + rand()%10,
two rand calls, x first).  The tail loop (nDx > 0) stores one jitter
point per 10 steps with y + rand()%nDx only -- exe `idiv [esp+0x24]`
(0x5CEB54) reads the nDx ARGUMENT HOME SLOT, which the >10 prologue
(0x5CEAC0) keeps current, so the divisor is the live remaining nDx, same
as ours' `rand() % nDx` before the decrement.  Ends with the unjittered
endpoint at pPoints[nIndex] and returns the index (eax = [esp+0x1C],
0x5CEB7C).  `this` is never read.

exe listing /tmp/task113/5CEA70.asm (entry 0x5CEA70, thiscall, 6 stack
args, ret 0x18); ours src/CInfinity.cpp GetPointsOctant0.  rand: exe
`_rand` 0x7e8160, ours' compat iwd2r_rand (mfc.h `#define rand()`) --
twin stub 'rand' (c46fea0 pattern), per-set rets; the stub default ret 0
covers the longer sets (both sides consume the sequence identically, so
the points still compare EQUAL).

Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::GetPointsOctant0',
    'short': 'CInfinity::GetPointsOctant0',
    'exe': 0x5CEA70,
    'ours': 'CInfinity::GetPointsOctant0',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {
        'rand_orig': 0x7E8160,   # _rand
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
    },
    'returns': 'u32',
}

PTS_POINTS = 32               # 256-byte pPoints block (>= start+jitter+end)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    pts = blk_alloc(PTS_POINTS * 8)
    ints = {k: blk_alloc(4) for k in ('sx', 'sy', 'dx', 'dy', 'xd')}

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pts', pts, PTS_POINTS * 8, 'ref')]
                + [(k, ints[k], 4, 'val')
                   for k in ('sx', 'sy', 'dx', 'dy', 'xd')])
    for k in ints:
        m.set_arg(k, 0, struct.pack('<i', inp[k]))

    # rand twin: exe _rand, ours iwd2r_rand (mfc.h `#define rand()`)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': 0}, 'rets': list(inp.get('rand', []))})
    return m


SETS = {
    # dx == 0: both loops skipped, start point duplicated at [1], ret 1.
    'dx0': dict(sx=100, sy=200, dx=0, dy=0, xd=1),
    # 0 < dx <= 10 straight to the tail loop; counter 9 never fires with
    # 5 steps, so no rand call at all.
    'dx5-nojitter': dict(sx=0, sy=0, dx=5, dy=2, xd=1),
    # dx == 10 exactly: the <=10 entry path keeps arg4's home slot at 10,
    # the tail loop fires the jitter store on step 10 with divisor 1.
    'dx10-exact': dict(sx=-40, sy=17, dx=10, dy=3, xd=1, rand=[3, 9]),
    # dx == 12: two >10 steps, then a 10-step tail, jitter at tail step
    # 10 (divisor 1), rets steer the two %10 draws.
    'dx12-tailjitter': dict(sx=5, sy=5, dx=12, dy=4, xd=1, rand=[4, 6]),
    # dx == 30, negative x direction: two %10 jitter stores in the >10
    # loop, one %dx store in the tail.
    'dx30-xdir-1': dict(sx=0, sy=0, dx=30, dy=9, xd=-1,
                        rand=[1, 2, 3, 4, 5]),
    # dx == 100, steep-ish dy: nine %10 stores (18 rands) then one %dx
    # store; the rets list runs out and both sides fall to default ret 0.
    'dx100-default0': dict(sx=10, sy=20, dx=100, dy=13, xd=1,
                           rand=[9, 8, 7, 6, 5, 4, 3, 2]),
    # negative dy seeds negative error terms through both loops.
    'dy-neg': dict(sx=1000, sy=2000, dx=14, dy=-6, xd=1, rand=[5, 7]),
    # single tail step, big start coordinates.
    'dx1-single': dict(sx=0x3000, sy=0x4000, dx=1, dy=0, xd=1),
}
