"""0x699E40 CScreenWorldMap::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 8 of the 13
basic blocks of the original.
No set reaches 0x699E4F, 0x699E63, 0x699E6B, 0x699E79, 0x699E8D
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x699E40, 194, 'CScreenWorldMap', 'CScreenWorldMap::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
