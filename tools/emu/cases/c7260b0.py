"""0x7260B0 CGameSpriteGroupedSpellList::sub_7260B0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x7260B0, 156, 'CGameSpriteGroupedSpellList', 'CGameSpriteGroupedSpellList::sub_7260B0', clean=True)

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
