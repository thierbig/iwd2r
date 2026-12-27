"""0x4D47D0 CUIControlButton::CUIControlButton, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 37 of the 41
basic blocks of the original.
no-panel drives the line-106 assert 0x4D4848 (panel == NULL; ours has
the same UTIL_ASSERT).  No set reaches 0x4D4B16/0x4D4B27 (the m_pText
assert: needs the array new to return NULL and the allocator stub is
action-based, so the m_new ret pin does not bind) or the post-assert
tails 0x4D485B/0x4D4B3C (the assert stub terminates first).

Without the fix (0x4D489A, each doubled anchor byte stays a byte) the set
doubled-anchor differs.
"""
import world

CASE = world.case(0x4D47D0, 902, 'CUIControlButton', 'CUIControlButton::CUIControlButton')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 21, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-4': {'seed': 17, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'doubled-anchor': {'seed': 10, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'no-panel': {'seed': 5, 'set': {'arg0': 0}},
    'no-mptext': {'seed': 6, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
        'm_new#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
