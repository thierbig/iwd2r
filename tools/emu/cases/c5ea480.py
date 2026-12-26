"""0x5EA480 CScreenCharacter::OnSoundItemSelect, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 32
basic blocks of the original.
"""
import world

CASE = world.case(0x5EA480, 402, 'CScreenCharacter', 'CScreenCharacter::OnSoundItemSelect')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 7},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
