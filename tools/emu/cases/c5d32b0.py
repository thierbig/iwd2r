"""0x5D32B0 CScreenChapter::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 9 of the 14
basic blocks of the original.
No set reaches 0x5D32BC, 0x5D32CA, 0x5D32D3, 0x5D32E1, 0x5D32F7
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x5D32B0, 158, 'CScreenChapter', 'CScreenChapter::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
