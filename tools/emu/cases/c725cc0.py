"""0x725CC0 CGameSpriteSpellList::sub_725CC0, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 9 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x725CC0, 105, 'CGameSpriteSpellList', 'CGameSpriteSpellList::sub_725CC0', clean=True)

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
