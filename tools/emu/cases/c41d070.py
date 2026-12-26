"""0x41D070 CAIScriptFile::ParsePoint, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 30 of the 30
basic blocks of the original.
"""
import world

CASE = world.case(0x41D070, 476, 'CAIScriptFile', 'CAIScriptFile::ParsePoint', skip=('CAIScriptFile::ParseError',))

SETS = {
    'draw-0': {'seed': 25},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 26},
    'draw-6': {'seed': 38},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
