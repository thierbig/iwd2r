"""0x5E7020 CScreenCharacter::OnRestButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
No set reaches the assertion at 0x5E704C.
"""
import world

CASE = world.case(0x5E7020, 384, 'CScreenCharacter', 'CScreenCharacter::OnRestButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
