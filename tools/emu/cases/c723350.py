"""0x723350 CGameSprite::HaveUnexportableItems, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x723350, 61, 'CGameSprite', 'CGameSprite::HaveUnexportableItems')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 765},
    'draw-2': {'seed': 26},
    'draw-3': {'seed': 38},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
