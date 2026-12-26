"""0x4E05B0 CUIControlEditMultiLine::OnMouseMove, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 60 of the 79
basic blocks of the original.
No set reaches 0x4E062E, 0x4E073B, 0x4E0741, 0x4E074C, 0x4E075A, 0x4E076F
(CUtil::FindOneOf), 0x4E0781, 0x4E079A, 0x4E07AB, 0x4E07AF, 0x4E07B6, 0x4E07B7,
0x4E07DF (CResCell::Release), 0x4E07F6 and 5 further blocks.
"""
import world

CASE = world.case(0x4E05B0, 1074, 'CUIControlEditMultiLine', 'CUIControlEditMultiLine::OnMouseMove')

SETS = {
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 34, 'set': {'this.field_878': 4294967295, 'GetStringLength#1.ret': 4294967295}},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 4},
    'draw-6': {'seed': 1, 'set': {'this.field_87A': 3}},
    'draw-7': {'seed': 34},
    'draw-8': {'seed': 23},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
