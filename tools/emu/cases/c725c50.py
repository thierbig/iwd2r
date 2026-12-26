"""0x725C50 CGameSpriteSpellList::sub_725C50, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x725C50, 112, 'CGameSpriteSpellList', 'CGameSpriteSpellList::sub_725C50', clean=True)

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 17},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
