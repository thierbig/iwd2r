"""0x717250 CGameSprite::sub_717250, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 38 of the 81
basic blocks of the original.
"""
import world

CASE = world.case(0x717250, 975, 'CGameSprite', 'CGameSprite::sub_717250', clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
