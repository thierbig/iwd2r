"""0x66E6A0 CUIControlButtonSpellbookSpellInfoIcon::Render, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 37 of the 51
basic blocks of the original.
No set reaches 0x66E7FF (CResRef::operator!=), 0x66E810, 0x66E814, 0x66E81F
(CRes::CancelRequest), 0x66E83B (CResRef::operator=), 0x66E85C, 0x66E87B
(CResRef::operator=), 0x66E898, 0x66E8FC, 0x66E938, 0x66E98F
(CVidCell::~CVidCell), 0x66E9A3, 0x66E9C0.

Left out: a render count below zero.
"""
import world

CASE = world.case(0x66E6A0, 826, 'CUIControlButtonSpellbookSpellInfoIcon', 'CUIControlButtonSpellbookSpellInfoIcon::Render')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 4},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
