"""0x722820 CGameSprite::sub_722820, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 32 of the 99
basic blocks of the original.
"""
import world

CASE = world.case(0x722820, 1296, 'CGameSprite', 'CGameSprite::sub_722820', clean=True)

SETS = {
    'draw-0': {'seed': 17},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 928},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 11},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 6},
    'draw-7': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
