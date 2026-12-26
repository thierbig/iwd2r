"""0x474E10 CGameArea::ProgressBarCallback, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x474E10, 236, 'CGameArea', 'CGameArea::ProgressBarCallback')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
