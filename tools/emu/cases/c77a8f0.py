"""0x77A8F0 CUIControlTextDisplayDialog::HighlightItem, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 3
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x77A8F0, 34, 'CUIControlTextDisplayDialog', 'CUIControlTextDisplayDialog::HighlightItem')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
