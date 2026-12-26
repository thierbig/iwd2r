"""0x5F89B0 CScreenCharacter::sub_5F89B0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 15
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5F89B0, 152, 'CScreenCharacter', 'CScreenCharacter::sub_5F89B0')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 17},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
