"""0x61CAE0 CUIControlEditCharGen::OnEditReturn, in a made-up world (tools/emu/world.py).

4 sets; they reach 11 of the 11 basic blocks of the original.
draw-0..2 are the search's seeds.  'retry' (added by hand) pins the
GetDeny stub's returns - first call DENIED (5), second SUCCESS (0) - so
the do/while retry je (0x61cb42/0x61cb4a, SHARED/DENIED) fires once and
the loop head 0x61CB14, which the first pass enters by fallthrough,
counts as a block.
"""
import world

CASE = world.case(0x61CAE0, 221, 'CUIControlEditCharGen', 'CUIControlEditCharGen::OnEditReturn')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 9},
    'retry': {'seed': 1, 'set': {'GetDeny#0.ret': 5, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
