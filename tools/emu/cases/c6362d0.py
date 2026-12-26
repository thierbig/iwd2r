"""0x6362D0 CScreenJournal::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 13
basic blocks of the original.
No set reaches 0x6362DC, 0x6362F0, 0x6362F8, 0x636306, 0x63631C
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x6362D0, 135, 'CScreenJournal', 'CScreenJournal::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
