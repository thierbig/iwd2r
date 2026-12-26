"""0x6F50A0 CGameSprite::sub_6F50A0, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 28 of the 40
basic blocks of the original.
"""
import world

CASE = world.case(0x6F50A0, 652, 'CGameSprite', 'CGameSprite::sub_6F50A0', clean=True)

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 27},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
