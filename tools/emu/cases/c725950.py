"""0x725950 CGameSpriteSpellList::Add, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 22 of the 38
basic blocks of the original.
"""
import world

CASE = world.case(0x725950, 503, 'CGameSpriteSpellList', 'CGameSpriteSpellList::Add', clean=True)

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 21},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
