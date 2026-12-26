"""0x65EF40 CUIControlScrollBarSaveGames::OnScrollDown, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 18
basic blocks of the original.
No set reaches the assertions at 0x65EF53, 0x65EFB5, 0x65EFE4, 0x65F00B.
"""
import world

CASE = world.case(0x65EF40, 254, 'CUIControlScrollBarSaveGames', 'CUIControlScrollBarSaveGames::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 268},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
