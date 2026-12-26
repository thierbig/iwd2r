"""0x707980 CGameSprite::SetTarget, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 48 of the 63
basic blocks of the original.
"""
import world

CASE = world.case(0x707980, 945, 'CGameSprite', 'CGameSprite::SetTarget', ours=('map', '?SetTarget@CGameSprite@@UAEXABVCPoint@@H@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0, 'set': {'this.m_pPath': 0}},
    'draw-3': {'seed': 0, 'set': {'this.m_animation.m_animation': 0}},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
