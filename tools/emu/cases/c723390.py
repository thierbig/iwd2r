"""0x723390 CGameSprite::SetMonkAbilities, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 50 of the 76
basic blocks of the original.
"""
import world

CASE = world.case(0x723390, 1099, 'CGameSprite', 'CGameSprite::SetMonkAbilities', clean=True)

SETS = {
    'draw-0': {'seed': 10},
    'draw-1': {'seed': 380},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 35},
    'draw-4': {'seed': 1, 'set': {'GetClassLevel#0.ret': 9}},
    'draw-5': {'seed': 380, 'set': {'GetClassLevel#0.ret': 28}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
