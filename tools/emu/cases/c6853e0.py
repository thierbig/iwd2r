"""0x6853E0 CUIControlButtonStoreOpenBag::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 25 of the 35
basic blocks of the original.
No set reaches the assertions at 0x68540B, 0x68542E, 0x68549E, 0x685508. No set
reaches 0x6854D4, 0x68553E.
"""
import world

CASE = world.case(0x6853E0, 424, 'CUIControlButtonStoreOpenBag', 'CUIControlButtonStoreOpenBag::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
