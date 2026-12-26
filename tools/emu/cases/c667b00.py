"""0x667B00 CUIControlButtonSinglePlayerPartySelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 4
basic blocks of the original.
No set reaches the assertion at 0x667B13. No set reaches 0x667B28.
"""
import world

CASE = world.case(0x667B00, 71, 'CUIControlButtonSinglePlayerPartySelection', 'CUIControlButtonSinglePlayerPartySelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
