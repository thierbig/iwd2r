"""0x661D90 CScreenSinglePlayer::UpdateMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 16 of the 24
basic blocks of the original.
No set reaches the assertions at 0x661DA5, 0x661DF0, 0x661E18, 0x661E4E.
"""
import world

CASE = world.case(0x661D90, 233, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
