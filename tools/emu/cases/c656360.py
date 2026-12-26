"""0x656360 CScreenOptions::UpdateSelectSoundsPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 31 of the 51
basic blocks of the original.
No set reaches the assertions at 0x656386, 0x6563BC, 0x6563EE, 0x656420,
0x656452, 0x65648C, 0x6564C6, 0x656500, 0x65653A, 0x656574.
"""
import world

CASE = world.case(0x656360, 581, 'CScreenOptions', 'CScreenOptions::UpdateSelectSoundsPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
