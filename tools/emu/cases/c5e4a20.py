"""0x5E4A20 CScreenCharacter::sub_5E4A20, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
No set reaches the assertion at 0x5E4A6F.
"""
import world

CASE = world.case(0x5E4A20, 268, 'CScreenCharacter', 'CScreenCharacter::sub_5E4A20')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
