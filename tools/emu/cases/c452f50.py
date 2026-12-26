"""0x452F50 CInfGameAreaLevel::CInfGameAreaLevel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
"""
import world

CASE = world.case(0x452F50, 47, 'CInfGameAreaLevel', 'CInfGameAreaLevel::CInfGameAreaLevel', ours=('map', '??0CInfGameAreaLevel@@QAE@ABVCString@@@Z'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
