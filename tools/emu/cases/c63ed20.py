"""0x63ED20 CUIControlButtonLoadScreenShot::Render, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 7 of the 18
basic blocks of the original.
No set reaches the assertion at 0x63EDCF. No set reaches 0x63ED6E, 0x63ED71,
0x63ED73, 0x63ED87, 0x63ED9A, 0x63EDAA, 0x63EDBB, 0x63EDE7, 0x63EE28
(CScreenLoad::DrawScreenShot).

Left out: the clip rectangle goes by value in the original.
"""
import world

CASE = world.case(0x63ED20, 363, 'CUIControlButtonLoadScreenShot', 'CUIControlButtonLoadScreenShot::Render')

SETS = {
    'draw-0': {'seed': 4},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
