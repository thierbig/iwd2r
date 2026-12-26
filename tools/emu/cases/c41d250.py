"""0x41D250 CAIScriptFile::ParseInt, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
"""
import world

CASE = world.case(0x41D250, 186, 'CAIScriptFile', 'CAIScriptFile::ParseInt')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'Find#0.ret': 0}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
