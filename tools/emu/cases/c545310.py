"""0x545310 CRuleTables::GetIntoxicationInfo, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 19
basic blocks of the original.
"""
import world

CASE = world.case(0x545310, 214, 'CRuleTables', 'CRuleTables::GetIntoxicationInfo')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
