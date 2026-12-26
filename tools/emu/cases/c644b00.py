"""0x644B00 CUIControlButtonMapAreaMap::RenderViewRect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x644B00, 444, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::RenderViewRect')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
