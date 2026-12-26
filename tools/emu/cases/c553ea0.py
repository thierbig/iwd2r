"""0x553EA0 CVisibilityMap::BltExploration3d(code, rDest) [static].

Builds a 6-vertex fan over rDest (verts[0] = tile center +16, the rest
the 4 corners walked round), colors each corner EXPLORESHADE/CLEARSHADE
by code bits 0..3, counts the set bits, and dispatches:
cnt==3 -> verts[0]=EXPLORESHADE + RenderFan(verts,6) (0x5540e7);
cnt==1 -> verts[0]=CLEARSHADE  + RenderFan(verts,6) (0x554124);
else   -> FillRect3d(&verts[1]) (0x55414a).  Bare `ret` epilogues and
`add esp,8/4` call sites = static __cdecl, caller pops (ours declared
static in src/CVisibility.h:84; address comment 0x553EA0 matches).

Compared payload is the calls lane: which callee fires, args normalized
by _norm -- both buffer pointers collapse to 'STACK*', the count 6 is a
literal -- and the void ret.  Everything else is frame-local: the
vertex floats and shade dwords are stack writes, which keep() drops
from the write sequence, and EXPLORESHADE/CLEARSHADE are read-only
.globals zero-initialized in both images whose values feed only those
invisible bytes.  Case 3 vs case 1 differ solely in verts[0].color, so
their tails are calls-lane-identical RenderFan(verts, 6); the set
matrix still walks every popcount boundary (0,1,2,3,4 set bits, high
bits ignored) through distinct code inputs.  Sensitivity: a wrong bit
test or count comparison picks the wrong callee and shows as a calls
DIFF, not a silent pass.
"""

import struct

EXE = {'fan': 0x7BD740, 'fill': 0x7BD140}
OURS = {'fan': ('map', '?RenderFan@CVidMode@@SAXPBUVERTEX_DESC@@H@Z'),
        'fill': ('map', '?FillRect3d@CVidMode@@SAXPBUVERTEX_DESC@@@Z')}

CASE = {
    'name': 'CVisibilityMap::BltExploration3d',
    'short': 'BltExploration3d: popcount(code&0xF) -> fan/rect draw',
    'exe': 0x553EA0,
    'ours': ('map', '?BltExploration3d@CVisibilityMap@@SAXEABVCRect@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 16,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    rect = blk_alloc(16)
    code_b = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', rect, CASE['this_size'],
                [('code', code_b, 4, 'val'), ('rDest', rect, 16, 'ref')])
    for key, name, nargs in (('fan', 'CVidMode::RenderFan', 2),
                             ('fill', 'CVidMode::FillRect3d', 1)):
        m.add_stub({'name': name, 'kind': 'code',
                    'addr': addrs[key + '_' + side], 'conv': 'cdecl',
                    'nargs': nargs, 'pop': 0})
    m.set_arg('code', 0, struct.pack('<I', inp['code']))
    m.set_arg('rDest', 0, struct.pack('<4i', *inp['rect']))
    return m


SETS = {
    # cnt=0 -> default arm: FillRect3d(&verts[1])
    'zero-bits': dict(code=0x00, rect=(96, 32, 128, 64)),
    # single bits -> cnt=1 -> RenderFan, verts[0]=CLEARSHADE
    'one-bit0': dict(code=0x01, rect=(96, 32, 128, 64)),
    'one-bit3': dict(code=0x08, rect=(320, 512, 352, 544)),
    # two set bits -> cnt=2 -> FillRect3d
    'two-adj': dict(code=0x03, rect=(96, 32, 128, 64)),
    'two-skip': dict(code=0x05, rect=(320, 512, 352, 544)),
    # three set bits -> cnt=3 -> RenderFan, verts[0]=EXPLORESHADE
    # (two different bit combos prove the count, not the pattern, picks
    # the arm)
    'three-123': dict(code=0x07, rect=(96, 32, 128, 64)),
    'three-alt': dict(code=0x0B, rect=(0, 0, 32, 32)),
    # all four -> cnt=4 -> FillRect3d
    'four-bits': dict(code=0x0F, rect=(320, 512, 352, 544)),
    # only bits above the mask -> cnt=0 -> FillRect3d (bits 4..7 untested
    # in the exe: plain `test dl,1/2/4/8` chains)
    'high-only': dict(code=0xF0, rect=(96, 32, 128, 64)),
    # high garbage around a live bit0 -> cnt=1 -> RenderFan
    'high-plus-bit0': dict(code=0x81, rect=(0, 0, 32, 32)),
    # large tile coords: int->float stays exact (< 2^24), exercises the
    # wider fild conversions
    'rect-big': dict(code=0x08, rect=(100000, 64000, 100032, 64032)),
}
