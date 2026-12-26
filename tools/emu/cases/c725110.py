"""0x725110 CGameSprite::sub_725110, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x725110, 250, 'CGameSprite', 'CGameSprite::sub_725110')

SETS = {
    'draw-0': {'seed': 21, 'set': {'arg0.0x0': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 653},
    'draw-5': {'seed': 1},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
