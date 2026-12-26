"""0x692A50 CScreenWorld::StartDeath, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 77 of the 84
basic blocks of the original.
"""
import world

CASE = world.case(0x692A50, 1030, 'CScreenWorld', 'CScreenWorld::StartDeath')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'this.field_EA4': 19}},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 483},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 106},
    'draw-7': {'seed': 15, 'set': {
        'SetInactiveRender#0.ret': 18,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-8': {'seed': 18},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
