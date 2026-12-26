"""0x75F3D0 CGameSprite::sub_75F3D0, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 38 of the 58
basic blocks of the original.
"""
import world

CASE = world.case(0x75F3D0, 1062, 'CGameSprite', 'CGameSprite::sub_75F3D0', clean=True)

SETS = {
    'draw-0': {'seed': 24},
    'draw-1': {'seed': 10},
    'draw-2': {'seed': 817},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 30},
    'draw-7': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
