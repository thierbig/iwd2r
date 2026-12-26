"""0x65A8F0 CScreenSave::EngineActivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 15
basic blocks of the original.
No set reaches 0x65A900, 0x65A90E, 0x65A917, 0x65A925
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x65A8F0, 197, 'CScreenSave', 'CScreenSave::EngineActivated')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
