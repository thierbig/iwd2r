"""0x5FAD80 CScreenConnection::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 9
basic blocks of the original.
No set reaches 0x5FADBC.
"""
import world

CASE = world.case(0x5FAD80, 71, 'CScreenConnection', 'CScreenConnection::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
