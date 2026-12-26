"""0x6926A0 CScreenWorld::HideInterface, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 15
basic blocks of the original.
No set reaches 0x692736.
"""
import world

CASE = world.case(0x6926A0, 426, 'CScreenWorld', 'CScreenWorld::HideInterface')

SETS = {
    'draw-0': {'seed': 4, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
    'draw-1': {'seed': 926, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
    'draw-2': {'seed': 6, 'set': {'chitin.m_pObjectGame.m_visibleArea': 11}},
    'draw-3': {'seed': 18, 'set': {'chitin.m_pObjectGame.m_visibleArea': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
