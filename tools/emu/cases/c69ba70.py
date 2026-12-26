"""0x69BA70 CScreenWorldMap::DrawMap, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 60 of the 106
basic blocks of the original.
No set reaches the assertions at 0x69BB10, 0x69C037, 0x69C148, 0x69C218. No set
reaches 0x69BB8D, 0x69BF2A, 0x69BF30, 0x69BF3A, 0x69BF41, 0x69BF4B, 0x69BF5F,
0x69BF69, 0x69BF74, 0x69BF7E, 0x69BF88, 0x69BF8C, 0x69BF96, 0x69BFA0 and 23
further blocks.

Without the fix (0x69C27C, the drawing answers TRUE) the sets draw-0, draw-3,
draw-4 differ.
"""
import world

CASE = world.case(0x69BA70, 2092, 'CScreenWorldMap', 'CScreenWorldMap::DrawMap')

SETS = {
    'draw-0': {'seed': 23},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 7},
    'draw-3': {'seed': 23, 'set': {'Demand#0.ret': 23}},
    'draw-4': {'seed': 23, 'set': {
        'sub_55A3A0#6.ret': 255,
        'this.m_aAreaRect.0x4.0x14': 256,
        'GetMarkerPosition#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
