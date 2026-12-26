"""0x77C610 CUIControlEncumbrance::SetEncumbrance, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 4
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77C610, 46, 'CUIControlEncumbrance', 'CUIControlEncumbrance::SetEncumbrance')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
