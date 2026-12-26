"""0x65EE50 CUIControlScrollBarSaveGames::OnScrollUp, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 16
basic blocks of the original.
No set reaches the assertions at 0x65EE63, 0x65EEAB, 0x65EEDA, 0x65EF02.
"""
import world

CASE = world.case(0x65EE50, 229, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
