"""0x6452E0 CUIControlButtonMapAreaMap::GetStartPosition, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 7
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6452E0, 103, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::GetStartPosition')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
