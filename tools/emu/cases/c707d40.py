"""0x707D40 CGameSprite::SetTarget, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 38 of the 40
basic blocks of the original.
"""
import world

CASE = world.case(0x707D40, 609, 'CGameSprite', 'CGameSprite::SetTarget', ours=('map', '?SetTarget@CGameSprite@@QAEXPAVCSearchRequest@@HE@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 306},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 3, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 8},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
