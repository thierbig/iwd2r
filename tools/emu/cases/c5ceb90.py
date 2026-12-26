"""0x5CEB90 CInfinity::GetPointsOctant1 -- the x/y-mirror of GetPointsOctant0
(c5cea70): the loop driver is nDy, the x error term carries nXDirection
(`add edi,[esp+0x2c]` under `jge`, 0x5CEBE4), y always increments
(`inc [esp+0x20]`, 0x5CEBF0).  Every 10th step stores a jittered point
(x + rand()%10, y + rand()%10, x drawn first, 0x5CEBFB/0x5CEC0C).  The
tail loop (nDy > 0) stores x + rand()%nDy -- exe `idiv ebp` (0x5CEC6D)
with ebp = the live remaining nDy -- and the UNjittered current y
(`mov [ebx+4], eax`, 0x5CEC7C).  Ends with the endpoint at
pPoints[nIndex] and returns the index (eax = [esp+0x28], 0x5CEC96).
`this` is never read.

exe listing /tmp/task113/5CEB90.asm (entry 0x5CEB90, thiscall, 6 stack
args, ret 0x18); ours src/CInfinity.cpp GetPointsOctant1.  rand: exe
`_rand` 0x7e8160, ours' compat iwd2r_rand (mfc.h `#define rand()`) --
twin stub 'rand' (c46fea0 pattern); stub default ret 0 covers sets whose
draw count outruns the rets list.

Expected verdict: EQUAL per set.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::GetPointsOctant1',
    'short': 'CInfinity::GetPointsOctant1',
    'exe': 0x5CEB90,
    'ours': 'CInfinity::GetPointsOctant1',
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
    # dy == 0: both loops skipped, start point duplicated at [1], ret 1.
    'dy0': dict(sx=100, sy=200, dx=0, dy=0, xd=1),
    # 0 < dy <= 10 straight to the tail loop; counter 9 never fires with
    # 5 steps, so no rand call at all.
    'dy5-nojitter': dict(sx=0, sy=0, dx=2, dy=5, xd=-1),
    # dy == 10 exactly: the <=10 entry path keeps arg5's home slot at 10,
    # the tail loop fires the jitter store on step 10 with divisor 1.
    'dy10-exact': dict(sx=17, sy=-40, dx=3, dy=10, xd=1, rand=[6, 2]),
    # dy == 12: two >10 steps, then a 10-step tail, jitter at tail step
    # 10 (divisor 1); y stays unjittered there.
    'dy12-tailjitter': dict(sx=5, sy=5, dx=4, dy=12, xd=1, rand=[7, 1]),
    # dy == 30, negative x direction: two %10 jitter stores in the >10
    # loop, one %dy store in the tail.
    'dy30-xdir-1': dict(sx=0, sy=0, dx=9, dy=30, xd=-1,
                        rand=[1, 2, 3, 4, 5]),
    # dy == 100: nine %10 stores (18 rands) then one %dy store; the rets
    # list runs out and both sides fall to default ret 0.
    'dy100-default0': dict(sx=10, sy=20, dx=13, dy=100, xd=1,
                           rand=[9, 8, 7, 6, 5, 4, 3, 2]),
    # negative dx seeds negative error terms through both loops.
    'dx-neg': dict(sx=1000, sy=2000, dx=-6, dy=14, xd=1, rand=[8, 4]),
    # single tail step, big start coordinates.
    'dy1-single': dict(sx=0x3000, sy=0x4000, dx=0, dy=1, xd=-1),
}
