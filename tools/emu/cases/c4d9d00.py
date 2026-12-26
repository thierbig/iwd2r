"""0x4D9D00 CUIControlEditMultiLine::CalculateNewLines, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 145 of the 191
basic blocks of the original.
No set reaches 0x4D9EB4, 0x4D9F49, 0x4D9FF3, 0x4DA00F, 0x4DA029, 0x4DA03B,
0x4DA04C (CVidFont::GetStringLength), 0x4DA060, 0x4DA06A, 0x4DA084, 0x4DA0A4,
0x4DA0C0, 0x4DA0D8, 0x4DA0ED and 32 further blocks.
"""
import world

CASE = world.case(0x4D9D00, 3339, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::CalculateNewLines')

SETS = {
    'draw-0': {'seed': 32, 'set': {'Find#1.ret': 0, 'FindOneOf#2.ret': 7}},
    'draw-1': {'seed': 2, 'set': {'arg0': 2}},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 32},
    'draw-6': {'seed': 11},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
