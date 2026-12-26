"""0x745450 CGameSprite::Formation, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 47 of the 63
basic blocks of the original.
"""
import world

CASE = world.case(0x745450, 1273, 'CGameSprite', 'CGameSprite::Formation', clean=True)

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 33},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 20},
    'draw-4': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 0, 'set': {'arg0.m_animation.m_animation': 0}},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 32},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
