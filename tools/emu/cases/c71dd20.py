"""0x71DD20 CGameSprite::InitializeWalkingSound, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 29 of the 50
basic blocks of the original.
"""
import world

CASE = world.case(0x71DD20, 647, 'CGameSprite', 'CGameSprite::InitializeWalkingSound', clean=True)

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 850},
    'draw-2': {'seed': 0, 'set': {'GetResObject#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
