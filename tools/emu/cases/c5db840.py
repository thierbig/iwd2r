"""0x5DB840 CScreenCharacter::UpdateSpellsPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 17 of the 23
basic blocks of the original.
No set reaches the assertions at 0x5DB871, 0x5DB8E9, 0x5DB924.
"""
import world

CASE = world.case(0x5DB840, 268, 'CScreenCharacter', 'CScreenCharacter::UpdateSpellsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
