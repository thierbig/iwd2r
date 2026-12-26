"""0x725B50 CGameSpriteSpellList::Remove, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 26 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x725B50, 243, 'CGameSpriteSpellList', 'CGameSpriteSpellList::Remove', clean=True)

SETS = {
    'draw-0': {'seed': 11},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 18},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 11, 'set': {'arg0.0x0': 1}},
    'draw-7': {'seed': 2},
    'draw-8': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
