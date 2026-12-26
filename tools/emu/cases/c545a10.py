"""0x545A10 CRuleTables::MapCharacterSpecializationToSchool, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.
"""
import world

CASE = world.case(0x545A10, 124, 'CRuleTables', 'CRuleTables::MapCharacterSpecializationToSchool')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 4, 'set': {'arg0': 4097}},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 14},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 16},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 24},
    'draw-8': {'seed': 16, 'set': {'arg0': 257}},
    'draw-9': {'seed': 1},
    'draw-10': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
