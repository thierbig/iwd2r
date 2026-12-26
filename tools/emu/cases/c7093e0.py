"""0x7093E0 CGameSprite::RenderSpriteEffect, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 51 of the 86
basic blocks of the original.
"""
import world

CASE = world.case(0x7093E0, 1907, 'CGameSprite', 'CGameSprite::RenderSpriteEffect', clean=True)

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 10, 'set': {'this.m_effectExtendDirection': 2}},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 10},
    'draw-5': {'seed': 20},
    'draw-6': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-7': {'seed': 3},
    'draw-8': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
