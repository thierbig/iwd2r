"""0x70A810 CGameSprite::Shatter, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 80 of the 93
basic blocks of the original.
"""
import world

CASE = world.case(0x70A810, 1547, 'CGameSprite', 'CGameSprite::Shatter')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 11},
    'draw-5': {'seed': 0, 'set': {'arg0': 2}},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-8': {'seed': 10, 'set': {'rand#89.ret': 3}},
    'draw-9': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
