"""0x648060 CUIControlButtonMoviesDone::OnLButtonClick, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 13
basic blocks of the original.
No set reaches the assertions at 0x648071, 0x648093, 0x6480D6.
"""
import world

CASE = world.case(0x648060, 155, 'CUIControlButtonMoviesDone', 'CUIControlButtonMoviesDone::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
