"""0x6406B0 CScreenMap::EngineActivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 26
basic blocks of the original.
No set reaches 0x6406CA, 0x6406D8, 0x6406E1, 0x6406EF
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x6406B0, 350, 'CScreenMap', 'CScreenMap::EngineActivated')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
