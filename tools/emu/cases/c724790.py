"""0x724790 CGameSprite::GetSpellsAtLevel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x724790, 176, 'CGameSprite', 'CGameSprite::GetSpellsAtLevel', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
