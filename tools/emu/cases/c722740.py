"""0x722740 CGameSprite::DropItemFromBag, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x722740, 220, 'CGameSprite', 'CGameSprite::DropItemFromBag', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
