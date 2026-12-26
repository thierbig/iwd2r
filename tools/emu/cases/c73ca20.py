"""0x73CA20 CGameSprite::sub_73CA20, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x73CA20, 137, 'CGameSprite', 'CGameSprite::sub_73CA20', clean=True)

SETS = {
    'draw-0': {'seed': 931, 'set': {'arg1.0x0': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
