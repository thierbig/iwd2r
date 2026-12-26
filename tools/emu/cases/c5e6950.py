"""0x5E6950 CScreenCharacter::CheckDropEquipment, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 24 of the 24
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x5E6950, 210, 'CScreenCharacter', 'CScreenCharacter::CheckDropEquipment')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
