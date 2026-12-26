"""0x7261F0 CGameSpriteGroupedSpellList::Find, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 8 of the 9
basic blocks of the original.
"""
import world

CASE = world.case(0x7261F0, 123, 'CGameSpriteGroupedSpellList', 'CGameSpriteGroupedSpellList::Find', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 7},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
