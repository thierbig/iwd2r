"""0x73C6A0 CGameSprite::sub_73C6A0, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 18 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x73C6A0, 272, 'CGameSprite', 'CGameSprite::sub_73C6A0')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 23},
    'draw-2': {'seed': 1, 'set': {'arg2.0x1c': 8}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 4},
    'draw-7': {'seed': 12},
    'draw-8': {'seed': 18},
    'draw-9': {'seed': 0, 'set': {'arg2.0x1c': 2}},
    'draw-10': {'seed': 1},
    'draw-11': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
