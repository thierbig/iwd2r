"""0x547620 CRuleTables::sub_547620, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 4 of the 6
basic blocks of the original.
"""
import world

CASE = world.case(0x547620, 72, 'CRuleTables', 'CRuleTables::sub_547620', clean=True)

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
