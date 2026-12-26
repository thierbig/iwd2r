"""0x63B410 CScreenLoad::EngineActivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 14 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x63B410, 233, 'CScreenLoad', 'CScreenLoad::EngineActivated')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 14},
    'draw-2': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
