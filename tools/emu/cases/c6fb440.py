"""0x6FB440 CGameSprite::sub_6FB440, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 30 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x6FB440, 493, 'CGameSprite', 'CGameSprite::sub_6FB440', clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 720},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-5': {'seed': 9, 'set': {'GetAbility#0.ret': 0}},
    'draw-6': {'seed': 11},
    'draw-7': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
