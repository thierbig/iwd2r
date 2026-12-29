"""0x621CE0 CUIControlButtonMonkPaladinSpecializationSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets.  draw-0..4 are the search's seeds; they reach 17 of the 18
basic blocks of the original.  'retry' (added by hand) pins the
GetDeny stub's returns - first call DENIED (5), second SUCCESS (0) -
so the do/while retry je (0x621d4d SHARED / 0x621d55 DENIED) fires
once and the loop head 0x621D20, which the first pass enters by
fallthrough, counts as a block.
"""
import world

CASE = world.case(0x621CE0, 348, 'CUIControlButtonMonkPaladinSpecializationSelection', 'CUIControlButtonMonkPaladinSpecializationSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'retry': {'seed': 6, 'set': {'GetDeny#0.ret': 5, 'GetDeny#1.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
