"""0x5E0200 CScreenCharacter::UpdateMiscInformation, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 74 of the 90
basic blocks of the original.
"""
import world

CASE = world.case(0x5E0200, 1663, 'CScreenCharacter', 'CScreenCharacter::UpdateMiscInformation')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
