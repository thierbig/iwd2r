"""0x4E1F00 CUIControlTextDisplay::CopyDisplay, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 43
basic blocks of the original.
No set reaches 0x4E1F1E, 0x4E1F6B, 0x4E1F73, 0x4E1F80, 0x4E1F88, 0x4E1F8F,
0x4E1F96, 0x4E1FA7, 0x4E1FA9, 0x4E1FB4, 0x4E1FCD, 0x4E1FCF, 0x4E1FDC, 0x4E1FE4
and 19 further blocks.
"""
import world

CASE = world.case(0x4E1F00, 491, 'CUIControlTextDisplay', 'CUIControlTextDisplay::CopyDisplay')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 28},
    'draw-2': {'seed': 0, 'set': {'arg0.m_plstStrings': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
