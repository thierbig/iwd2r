"""0x4E2420 CUIControlTextDisplay::UnHighlightItem, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 5 of the 7
basic blocks of the original.
No set reaches 0x4E2436, 0x4E244C.
"""
import world

CASE = world.case(0x4E2420, 82, 'CUIControlTextDisplay', 'CUIControlTextDisplay::UnHighlightItem')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
