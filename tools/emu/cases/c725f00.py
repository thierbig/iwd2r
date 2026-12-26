"""0x725F00 CGameSpriteGroupedSpellList::sub_725F00, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 6 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x725F00, 27, 'CGameSpriteGroupedSpellList', 'CGameSpriteGroupedSpellList::sub_725F00', clean=True)

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
