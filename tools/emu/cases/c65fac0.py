"""0x65FAC0 CScreenSinglePlayer::CScreenSinglePlayer, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 100 of the 100
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x65FAC0, 3170, 'CScreenSinglePlayer', 'CScreenSinglePlayer::CScreenSinglePlayer', real=('CKeyInfo::CKeyInfo',))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
