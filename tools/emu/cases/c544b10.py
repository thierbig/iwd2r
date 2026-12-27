"""0x544B10 CRuleTables::IsUsableByAlignment, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach all 31
basic blocks of the original.

draw-4..8 pin one dwNotUsableBy group bit at a time with an nAlignment
outside that group's match set, so the FALSE-return arm of each group
runs (first match wins, one arm per set; constants 0x847cf8..0x847d00
are the nine alignment enums LG NG CG LN TN CN LE NE CE).
"""
import world

CASE = world.case(0x544B10, 224, 'CRuleTables', 'CRuleTables::IsUsableByAlignment')

SETS = {
    'draw-0': {'seed': 19},
    'draw-1': {'seed': 172},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2, 'set': {'arg0': 0x8000, 'arg1': 0x32}},
    'draw-5': {'seed': 3, 'set': {'arg0': 0x2000, 'arg1': 0x13}},
    'draw-6': {'seed': 4, 'set': {'arg0': 0x10000, 'arg1': 0x11}},
    'draw-7': {'seed': 5, 'set': {'arg0': 0x20000, 'arg1': 0x21}},
    'draw-8': {'seed': 6, 'set': {'arg0': 0x1000, 'arg1': 0x31}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
