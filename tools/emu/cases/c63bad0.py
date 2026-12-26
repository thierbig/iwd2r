"""0x63BAD0 CScreenLoad::UpdateMainPanel, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 41 of the 61
basic blocks of the original.
No set reaches the assertions at 0x63BAFE, 0x63BB4E, 0x63BB75, 0x63BB9D,
0x63BBFD, 0x63BC1E, 0x63BC67, 0x63BC88, 0x63BCD1, 0x63BD12.
"""
import world

CASE = world.case(0x63BAD0, 934, 'CScreenLoad', 'CScreenLoad::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
