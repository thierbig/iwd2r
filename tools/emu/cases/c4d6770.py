"""0x4D6770 CUIControlEdit::CUIControlEdit, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 44 of the 48
basic blocks of the original.
No set reaches the assertion at 0x4D6845. No set reaches 0x4D6A83
(CResRef::operator=), 0x4D6A9A.

Without the fix (commit f65b22356) the sets draw-0, draw-1, draw-2, draw-3,
draw-4 differ.
"""
import world

CASE = world.case(0x4D6770, 1039, 'CUIControlEdit', 'CUIControlEdit::CUIControlEdit')

SETS = {
    'draw-0': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 5, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 8, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'GetResObject#3.ret:type': 'CResCell*',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
