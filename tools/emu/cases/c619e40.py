"""0x619E40 CUIControlButtonCharGenAbilitiesReroll::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets.  draw-0..2 are the search's seeds; they reach 8 of the 9
basic blocks of the original.  'retry' (added by hand) pins the
GetDeny stub's returns - first call DENIED (5), second SUCCESS (0) -
so the do/while retry je (0x619e85 SHARED / 0x619e8d DENIED) fires
once and the loop head 0x619E57, which the first pass enters by
fallthrough, counts as a block.
"""
import world

CASE = world.case(0x619E40, 159, 'CUIControlButtonCharGenAbilitiesReroll', 'CUIControlButtonCharGenAbilitiesReroll::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'retry': {'seed': 0, 'set': {'GetDeny#0.ret': 5, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
