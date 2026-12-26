"""0x41CDB0 CAIScriptFile::DecodeTriggerID, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 13 of the 13
basic blocks of the original.
"""
import world

CASE = world.case(0x41CDB0, 253, 'CAIScriptFile', 'CAIScriptFile::DecodeTriggerID')

SETS = {
    'draw-0': {'seed': 0, 'set': {'Find#0.ret': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 0, 'set': {'Find#0.ret': 0, 'ParseError#0.ret': 0}},
    'draw-3': {'seed': 0, 'set': {'Find#0.ret': 0, 'ParseError#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
