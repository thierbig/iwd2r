"""0x6F3B80 CGameSprite::sub_6F3B80, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 70 of the 89
basic blocks of the original.
"""
import world

CASE = world.case(0x6F3B80, 1381, 'CGameSprite', 'CGameSprite::sub_6F3B80', clean=True)

SETS = {
    'draw-0': {'seed': 20},
    'draw-1': {'seed': 5, 'set': {'this.m_activeImprisonment': 1}},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 10},
    'draw-7': {'seed': 34},
    'draw-8': {'seed': 6},
    'draw-9': {'seed': 0, 'set': {'arg2': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
