"""0x6436B0 CUIControlButtonMapAreaMap::ConvertScreenToWorldCoords, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x6436B0, 233, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::ConvertScreenToWorldCoords')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 9},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
