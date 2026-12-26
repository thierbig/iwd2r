"""0x7449D0 CGameSprite::Recoil, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x7449D0, 322, 'CGameSprite', 'CGameSprite::Recoil', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
