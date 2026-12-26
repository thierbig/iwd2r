"""0x686870 CScreenWorld::GetSelectedCharacter, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 23 of the 24
basic blocks of the original.
No set reaches 0x6869AB.

Without the fix (0x686986) the set draw-2 differs.
"""
import world

CASE = world.case(0x686870, 333, 'CScreenWorld', 'CScreenWorld::GetSelectedCharacter')

SETS = {
    'draw-0': {'seed': 22, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 22, 'set': {'chitin.m_pObjectGame.m_nCharacters': 1}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
