"""0x6442F0 CUIControlButtonMapAreaMap::RenderCharacters, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
Every block is reached.

Without the fix (commit fa26d04c9) the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x6442F0, 148, 'CUIControlButtonMapAreaMap', 'CUIControlButtonMapAreaMap::RenderCharacters')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
