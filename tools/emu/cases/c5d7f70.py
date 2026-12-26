"""0x5D7F70 CScreenCharacter::UpdateCustomPortraitsPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 31 of the 40
basic blocks of the original.
No set reaches the assertions at 0x5D7FD0, 0x5D7FF9, 0x5D80A2. No set reaches
0x5D816E.
"""
import world

CASE = world.case(0x5D7F70, 529, 'CScreenCharacter', 'CScreenCharacter::UpdateCustomPortraitsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
