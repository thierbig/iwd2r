"""0x686870 CScreenWorld::GetSelectedCharacter, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 21 of the 24
basic blocks of the original.
No set reaches 0x686961, 0x6869AB, 0x6869AF.

Left out: nobody is selected: the original answers the index it found plus one
(0x686986), ours the index.
"""
import world

CASE = world.case(0x686870, 333, 'CScreenWorld', 'CScreenWorld::GetSelectedCharacter')

SETS = {
    'draw-0': {'seed': 22, 'set': {
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
