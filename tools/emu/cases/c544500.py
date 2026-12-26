"""0x544500 CRuleTables::GetScriptDescription, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 23 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x544500, 427, 'CRuleTables', 'CRuleTables::GetScriptDescription')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
