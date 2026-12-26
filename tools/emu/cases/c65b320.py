"""0x65B320 CScreenSave::OnSaveButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 14 of the 19
basic blocks of the original.
No set reaches the assertions at 0x65B38C, 0x65B3C5.
"""
import world

CASE = world.case(0x65B320, 261, 'CScreenSave', 'CScreenSave::OnSaveButtonClick')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 11},
    'draw-3': {'seed': 12},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
