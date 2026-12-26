"""0x691140 CScreenWorld::StartCommand, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 35
basic blocks of the original.
No set reaches 0x69118C, 0x691191.
"""
import world

CASE = world.case(0x691140, 305, 'CScreenWorld', 'CScreenWorld::StartCommand')

SETS = {
    'draw-0': {'seed': 5, 'set': {'this.field_EA4': 6}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 1, 'set': {'this.field_EA4': 21}},
    'draw-5': {'seed': 5, 'set': {
        'this.field_EA4': 6,
        'SetActive#1.ret': 49,
        'CUIControlBase->SetActive#3.ret': 11,
    }},
    'draw-6': {'seed': 15, 'set': {'StopContainer#0.ret': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
