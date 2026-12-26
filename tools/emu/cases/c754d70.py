"""0x754D70 CGameSprite::DropItem, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 24 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x754D70, 361, 'CGameSprite', 'CGameSprite::DropItem', ours=('map', '?DropItem@CGameSprite@@QAEFF@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 34},
    'draw-1': {'seed': 83},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 9},
    'draw-7': {'seed': 33},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
