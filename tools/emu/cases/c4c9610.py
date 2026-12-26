"""0x4C9610 CGameSound::SetActive, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x4C9610, 93, 'CGameSound', 'CGameSound::SetActive')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 26},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
