"""0x60FEE0 CScreenCreateChar::UpdateClericWizardSpecializationPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 58 of the 61
basic blocks of the original.
No set reaches the assertion at 0x60FFA2.
"""
import world

CASE = world.case(0x60FEE0, 680, 'CScreenCreateChar', 'CScreenCreateChar::UpdateClericWizardSpecializationPanel')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
