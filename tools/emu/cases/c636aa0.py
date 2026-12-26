"""0x636AA0 CScreenJournal::UpdateMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 33 of the 41
basic blocks of the original.
No set reaches the assertions at 0x636AD9, 0x636B58, 0x636BC4, 0x636CC9.

Without the fix (commit 250b5cc7e) the sets draw-0, draw-1 differ.
"""
import world

CASE = world.case(0x636AA0, 658, 'CScreenJournal', 'CScreenJournal::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
