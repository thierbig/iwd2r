"""0x638E40 CScreenKeymaps::EngineActivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 6 of the 10
basic blocks of the original.
No set reaches 0x638E4C, 0x638E60, 0x638E68, 0x638E76
(CScreenWorld::TogglePauseGame).
"""
import world

CASE = world.case(0x638E40, 114, 'CScreenKeymaps', 'CScreenKeymaps::EngineActivated')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
