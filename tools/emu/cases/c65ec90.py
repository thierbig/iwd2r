"""0x65EC90 CUIControlButtonSavePortrait::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 21
basic blocks of the original.
No set reaches the assertion at 0x65ED3F. No set reaches 0x65ECDE, 0x65ECE1,
0x65ECE3, 0x65ECF7, 0x65ED0A, 0x65ED1A, 0x65ED2B, 0x65ED57, 0x65ED61, 0x65ED7D,
0x65ED83, 0x65EDC1 (CScreenSave::DrawPortrait).

Left out: the clip rectangle goes by value in the original.
"""
import world

CASE = world.case(0x65EC90, 416, 'CUIControlButtonSavePortrait', 'CUIControlButtonSavePortrait::Render')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
