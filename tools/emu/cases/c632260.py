"""0x632260 CUIControlButtonInventoryColor::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 23 of the 38
basic blocks of the original.
No set reaches the assertion at 0x6324D0. No set reaches 0x632295, 0x632370,
0x63237F, 0x63238B, 0x632397, 0x6323A3, 0x6323C5, 0x6323CC
(CGameObjectArray::ReleaseShare), 0x6323F2, 0x632458 (CVidPalette::SetRange),
0x63249E (CVidCell::SetPalette), 0x6324B0, 0x6324CC.

Left out: an invalid character number, where ours asserts.
"""
import world

CASE = world.case(0x632260, 663, 'CUIControlButtonInventoryColor', 'CUIControlButtonInventoryColor::Render')

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 16},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 18},
    'draw-5': {'seed': 30},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
