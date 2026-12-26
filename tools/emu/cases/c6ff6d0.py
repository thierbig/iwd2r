"""0x6FF6D0 CGameSprite::MoveToFront, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 29 of the 32
basic blocks of the original.
"""
import world

CASE = world.case(0x6FF6D0, 462, 'CGameSprite', 'CGameSprite::MoveToFront', clean=True)

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 4},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 12},
    'draw-8': {'seed': 26},
    'draw-9': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-10': {'seed': 7},
    'draw-11': {'seed': 30},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
