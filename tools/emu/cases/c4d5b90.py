"""0x4D5B90 CUIControlSlider::CUIControlSlider, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 48 of the 55
basic blocks of the original.
No set reaches the assertion at 0x4D5BF8. No set reaches 0x4D5E2C
(CResRef::operator=), 0x4D5E43, 0x4D5EA1 (CRes::CancelRequest), 0x4D5EF7
(CResRef::operator=), 0x4D5F0E.

Left out: negative frame sizes doubled for the double-size screen (no such
frame).
"""
import world

CASE = world.case(0x4D5B90, 1002, 'CUIControlSlider', 'CUIControlSlider::CUIControlSlider')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 30, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 5, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
