"""0x643180 CUIControlButtonMapAreaMap::OnMouseMove, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x643180, 355, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::OnMouseMove')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
