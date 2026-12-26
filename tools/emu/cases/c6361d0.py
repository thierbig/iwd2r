"""0x6361D0 CScreenJournal::EngineActivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 15 of the 19
basic blocks of the original.
No set reaches 0x6361DF, 0x6361ED, 0x6361F6, 0x636204
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x6361D0, 246, 'CScreenJournal', 'CScreenJournal::EngineActivated')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
