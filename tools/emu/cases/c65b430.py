"""0x65B430 CScreenSave::OnDeleteButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 16 of the 21
basic blocks of the original.
No set reaches the assertions at 0x65B492, 0x65B4EC.
"""
import world

CASE = world.case(0x65B430, 321, 'CScreenSave', 'CScreenSave::OnDeleteButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
