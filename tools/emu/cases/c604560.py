"""0x604560 CUIControlEditConnectionWithDefault::CUIControlEditConnectionWithDefault, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 34 of the 35
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x604560, 568, 'CUIControlEditConnectionWithDefault', 'CUIControlEditConnectionWithDefault::CUIControlEditConnectionWithDefault')

SETS = {
    'draw-0': {'seed': 7},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 4},
    'draw-3': {'seed': 5},
    'draw-4': {'seed': 0, 'set': {'arg2': 3}},
    'draw-5': {'seed': 4, 'set': {'arg2': 2}},
    'draw-6': {'seed': 0},
    'draw-7': {'seed': 7, 'set': {'chitin.m_bStartUpConnect': 1, 'GetStartUpAddress#0.ret': 2}},
    'draw-8': {'seed': 0, 'set': {
        'arg2': 3,
        'chitin.m_bStartUpConnect': 1,
        'CBaldurChitin->GetIniFileName#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
