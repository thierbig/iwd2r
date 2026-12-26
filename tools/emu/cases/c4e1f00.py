"""0x4E1F00 CUIControlTextDisplay::CopyDisplay, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 39 of the 43
basic blocks of the original.
No set reaches the assertion at 0x4E1F53. No set reaches 0x4E1F1E, 0x4E2097.
"""
import world

CASE = world.case(0x4E1F00, 491, 'CUIControlTextDisplay', 'CUIControlTextDisplay::CopyDisplay')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n2:node:CDisplayString*:2:2',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 3,
    }},
    'draw-1': {'seed': 530, 'set': {
        'arg0.m_plstStrings.count': 4,
        'this.m_size.cy': 10,
        'this.field_AB6': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'arg0.m_size.cy': 50,
        'this.field_A6A': 6,
        'arg0.field_A6A': 2,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 10,
        'this.field_A6A': 6,
        'arg0.field_A6A': 3,
    }},
    'draw-3': {'seed': 1, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 3,
    }},
    'draw-4': {'seed': 3, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n2:node:CDisplayString*:2:2',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 1,
        'arg0.field_A6A': 2,
    }},
    'draw-5': {'seed': 10, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n3:node:CDisplayString*:1:3',
        'this.m_size.cy': 10,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 3,
        'arg0.field_A6A': 1,
    }},
    'draw-6': {'seed': 13, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n0:node:CDisplayString*:4:0',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 2,
        'arg0.field_A6A': 2,
    }},
    'draw-7': {'seed': 2, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 0,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n0:node:CDisplayString*:4:0',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 50,
        'this.field_A6A': 2,
        'arg0.field_A6A': 1,
    }},
    'draw-8': {'seed': 4, 'set': {
        'this.field_AB6': 0,
        'arg0.m_plstStrings.count': 4,
        'arg0.m_posTopString': '&arg0.m_plstStrings.n1:node:CDisplayString*:3:1',
        'this.m_size.cy': 50,
        'arg0.m_size.cy': 30,
        'this.field_A6A': 2,
        'arg0.field_A6A': 6,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
