"""0x725270 CGameSprite::sub_725270, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x725270, 179, 'CGameSprite', 'CGameSprite::sub_725270')

SETS = {
    'draw-0': {'seed': 21},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0, 'set': {'Find#0.ret': 1}},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
