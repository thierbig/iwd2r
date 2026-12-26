"""0x75B280 CGameSprite::EscapeArea, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 31 of the 149
basic blocks of the original.
"""
import world

CASE = world.case(0x75B280, 2535, 'CGameSprite', 'CGameSprite::EscapeArea', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 5},
    'draw-6': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
