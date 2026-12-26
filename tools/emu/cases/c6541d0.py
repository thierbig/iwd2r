"""0x6541D0 CScreenOptions::EngineInitialized, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 33 of the 35
basic blocks of the original.
No set reaches 0x654295, 0x6542A6 (CUIManager::AddPanel).
"""
import world

CASE = world.case(0x6541D0, 462, 'CScreenOptions', 'CScreenOptions::EngineInitialized')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
