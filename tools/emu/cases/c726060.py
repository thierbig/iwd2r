"""0x726060 CGameSpriteGroupedSpellList::sub_726060, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 5
basic blocks of the original.
"""
import world

CASE = world.case(0x726060, 77, 'CGameSpriteGroupedSpellList', 'CGameSpriteGroupedSpellList::sub_726060', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
