"""0x6F3A30 CGameSprite::AddBlood, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x6F3A30, 325, 'CGameSprite', 'CGameSprite::AddBlood')

SETS = {
    'draw-0': {'seed': 250},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 250, 'set': {'this.m_animation.m_animation': 0}},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
