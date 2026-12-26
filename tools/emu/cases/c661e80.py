"""0x661E80 CScreenSinglePlayer::CheckEnableCharacters, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
No set reaches the assertion at 0x661E9D.
"""
import world

CASE = world.case(0x661E80, 190, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CheckEnableCharacters')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
