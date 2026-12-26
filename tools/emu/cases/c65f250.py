"""0x65F250 CUIControlScrollBarSaveGames::OnScroll, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 15
basic blocks of the original.
No set reaches the assertions at 0x65F263, 0x65F2B8, 0x65F2E6, 0x65F30E.
"""
import world

CASE = world.case(0x65F250, 241, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnScroll')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
