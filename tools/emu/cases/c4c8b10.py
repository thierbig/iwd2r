"""0x4C8B10 CGameSound::CGameSound, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 49 of the 72
basic blocks of the original.
"""
import world

CASE = world.case(0x4C8B10, 1239, 'CGameSound', 'CGameSound::CGameSound')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 23},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 30},
    'draw-5': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
