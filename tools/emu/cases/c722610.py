"""0x722610 CGameSprite::TakeItemBags, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x722610, 290, 'CGameSprite', 'CGameSprite::TakeItemBags')

SETS = {
    'draw-0': {'seed': 14},
    'draw-1': {'seed': 401},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 15},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
