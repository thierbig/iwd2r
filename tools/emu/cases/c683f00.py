"""0x683F00 CUIControlButtonStoreRequesterItem::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 34 of the 40
basic blocks of the original.
No set reaches the assertions at 0x684053, 0x684071. No set reaches 0x683FBF,
0x68402E (CVidCell::SequenceSet).

Without the fix (0x683FD0, no assertion for an empty name; no frame size asked)
the sets draw-0, draw-1, draw-4 differ.

Left out: a render count below zero.
"""
import world

CASE = world.case(0x683F00, 775, 'CUIControlButtonStoreRequesterItem', 'CUIControlButtonStoreRequesterItem::Render')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 0,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'draw-1': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'',
        'this.m_nRenderCount': 0,
    }},
    'draw-2': {'seed': 13, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 0,
    }},
    'draw-3': {'seed': 17, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 0,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'draw-4': {'seed': 6, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'draw-5': {'seed': 7, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
