"""0x4E1DA0 CUIControlTextDisplay::~CUIControlTextDisplay, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 21 of the 22
basic blocks of the original.
No set reaches 0x4E1E15.

Left out: the text freed inside the destructor of an empty string.
"""
import world

CASE = world.case(0x4E1DA0, 292, 'CUIControlTextDisplay', 'CUIControlTextDisplay::~CUIControlTextDisplay')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 13},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
