"""0x700F20 CGameSprite::MakeGlobal, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x700F20, 189, 'CGameSprite', 'CGameSprite::MakeGlobal', clean=True)

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
