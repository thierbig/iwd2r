"""0x642F70 CUIControlButtonMapAreaMap::OnLButtonUp, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
No set reaches 0x642FBC.
"""
import world

CASE = world.case(0x642F70, 104, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnLButtonUp')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
