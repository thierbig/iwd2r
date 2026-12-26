"""0x63EFC0 CUIControlButtonLoadPortrait::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 18
basic blocks of the original.
No set reaches the assertion at 0x63F06F. No set reaches 0x63F00E, 0x63F011,
0x63F013, 0x63F027, 0x63F03A, 0x63F04A, 0x63F05B, 0x63F087, 0x63F0C8
(CScreenLoad::DrawPortrait).

Left out: the clip rectangle goes by value in the original.
"""
import world

CASE = world.case(0x63EFC0, 387, 'CUIControlButtonLoadPortrait', 'CUIControlButtonLoadPortrait::Render')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
