"""0x722530 CGameSprite::FindItemBags, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x722530, 222, 'CGameSprite', 'CGameSprite::FindItemBags')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0, 'set': {'arg1': 4}},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
