"""0x697970 CUIControlButtonClock::CUIControlButtonClock, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 37 of the 43
basic blocks of the original.
No set reaches 0x697A0C, 0x697A56 (CResRef::operator=), 0x697A6D, 0x697AE4,
0x697B2E (CResRef::operator=), 0x697B45.
"""
import world

CASE = world.case(0x697970, 651, 'CUIControlButtonClock', 'CUIControlButtonClock::CUIControlButtonClock')

SETS = {
    'draw-0': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#0.ret': 0,
    }},
    'draw-2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#1.ret': 0,
    }},
    'draw-3': {'seed': 18, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 27, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
