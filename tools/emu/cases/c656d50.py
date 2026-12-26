"""0x656D50 CScreenOptions::UpdateAutoPausePanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 37 of the 61
basic blocks of the original.
No set reaches the assertions at 0x656D76, 0x656DAC, 0x656DE1, 0x656E16,
0x656E4B, 0x656E80, 0x656EB5, 0x656EEA, 0x656F1F, 0x656F54, 0x656F8B, 0x656FC3.
"""
import world

CASE = world.case(0x656D50, 668, 'CScreenOptions', 'CScreenOptions::UpdateAutoPausePanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
