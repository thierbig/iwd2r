"""0x725840 CGameSprite::sub_725840, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 17 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x725840, 257, 'CGameSprite', 'CGameSprite::sub_725840')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
