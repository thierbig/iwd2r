"""0x41CF90 CAIScriptFile::DecodeSpecialCase, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 11 of the 11
basic blocks of the original.
"""
import world

CASE = world.case(0x41CF90, 209, 'CAIScriptFile', 'CAIScriptFile::DecodeSpecialCase')

SETS = {
    'draw-0': {'seed': 0, 'set': {'Find#0.ret': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'Find#0.ret': 0, 'ParseError#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'Find#0.ret': 0, 'ParseError#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
