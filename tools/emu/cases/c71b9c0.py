"""0x71B9C0 CGameSprite::AddSpecialAbility, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 34 of the 35
basic blocks of the original.
"""
import world

CASE = world.case(0x71B9C0, 668, 'CGameSprite', 'CGameSprite::AddSpecialAbility')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 28},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 10},
    'draw-4': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
