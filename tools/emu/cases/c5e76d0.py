"""0x5E76D0 CScreenCharacter::UpdateCustomizePanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 18
basic blocks of the original.
No set reaches the assertions at 0x5E76E5, 0x5E7731, 0x5E7760.
"""
import world

CASE = world.case(0x5E76D0, 182, 'CScreenCharacter', 'CScreenCharacter::UpdateCustomizePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 24},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
