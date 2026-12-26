"""0x544B10 CRuleTables::IsUsableByAlignment, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 26 of the 31
basic blocks of the original.
"""
import world

CASE = world.case(0x544B10, 224, 'CRuleTables', 'CRuleTables::IsUsableByAlignment')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 172},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
