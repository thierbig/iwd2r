"""0x706FE0 CGameSprite::InitBlur, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 26 of the 30
basic blocks of the original.
"""
import world

CASE = world.case(0x706FE0, 389, 'CGameSprite', 'CGameSprite::InitBlur')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-4': {'seed': 0, 'set': {'this.m_nDirection': 14, 'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 0, 'set': {'this.m_animation.m_animation': 0, 'this.m_nDirection': 9}},
    'draw-6': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
