"""0x65A9C0 CScreenSave::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 13
basic blocks of the original.
No set reaches 0x65A9CC, 0x65A9E0, 0x65A9E8, 0x65A9F6, 0x65AA0C
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x65A9C0, 135, 'CScreenSave', 'CScreenSave::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
