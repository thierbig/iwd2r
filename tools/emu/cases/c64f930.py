"""0x64F930 CUIControlButtonSinglePlayerPortrait::SetPortrait, in a made-up world (tools/emu/world.py).

4 sets, most of them found by the search in that module; they reach 5 of the 5
basic blocks of the original.
Every block is reached.
same-portrait differs without the fix: the button repaints all the same.
"""
import world

CASE = world.case(0x64F930, 59, 'CUIControlButtonSinglePlayerPortrait', 'CUIControlButtonSinglePlayerPortrait::SetPortrait')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'same-portrait': {'seed': 0, 'set': {'arg0': b'NMAN1S\0\0', 'this.m_portraitResRef': b'NMAN1S\0\0'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
