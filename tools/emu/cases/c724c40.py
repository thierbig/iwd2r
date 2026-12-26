"""0x724C40 CGameSprite::sub_724C40, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 14
basic blocks of the original.
"""
import world

CASE = world.case(0x724C40, 234, 'CGameSprite', 'CGameSprite::sub_724C40', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
