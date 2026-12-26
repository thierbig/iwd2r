"""0x6FF320 CGameSprite::DropSearchRequest, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x6FF320, 234, 'CGameSprite', 'CGameSprite::DropSearchRequest')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 0, 'set': {'this.m_currentSearchRequest': 0}},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
