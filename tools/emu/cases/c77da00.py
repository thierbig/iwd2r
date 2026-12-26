"""0x77DA00 CUIControlButtonCharacterPortrait::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 37 of the 43
basic blocks of the original.
No set reaches 0x77DB17, 0x77DB1D, 0x77DB33 (CResRef::operator=), 0x77DB47,
0x77DB67, 0x77DC86 (CVidBitmap::~CVidBitmap).
"""
import world

CASE = world.case(0x77DA00, 694, 'CUIControlButtonCharacterPortrait', 'CUIControlButtonCharacterPortrait::Render')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 5},
    'draw-5': {'seed': 1, 'set': {'GetBitCount#1.ret': 85, '~CVidBitmap#0.ret': 2, 'this.m_bActive': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
