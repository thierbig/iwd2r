"""0x692E80 CScreenWorld::StopDeath, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 25 of the 27
basic blocks of the original.
No set reaches the assertion at 0x692E93.
"""
import world

CASE = world.case(0x692E80, 325, 'CScreenWorld', 'CScreenWorld::StopDeath')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
