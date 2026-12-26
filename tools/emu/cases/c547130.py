"""0x547130 CRuleTables::GetMaxSpellLevel, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 32 of the 33
basic blocks of the original.
"""
import world

CASE = world.case(0x547130, 391, 'CRuleTables', 'CRuleTables::GetMaxSpellLevel')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 8},
    'draw-5': {'seed': 15},
    'draw-6': {'seed': 25},
    'draw-7': {'seed': 0, 'set': {'arg0.0x0': 11}},
    'draw-8': {'seed': 2, 'set': {'arg0.0x0': 3}},
    'draw-9': {'seed': 2, 'set': {'arg0.0x0': 10}},
    'draw-10': {'seed': 2, 'set': {'arg0.0x0': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
