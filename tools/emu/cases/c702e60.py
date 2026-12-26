"""0x702E60 CGameSprite::GetLength, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 41 of the 50
basic blocks of the original.
"""
import world

CASE = world.case(0x702E60, 770, 'CGameSprite', 'CGameSprite::GetLength')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 8},
    'draw-4': {'seed': 10},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
