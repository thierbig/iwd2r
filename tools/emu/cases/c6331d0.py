"""0x6331D0 CUIControlButtonInventoryRequesterItem::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 33 of the 39
basic blocks of the original.
No set reaches the assertions at 0x633323, 0x633341. No set reaches 0x63328F,
0x6332FE (CVidCell::SequenceSet).

Without the fix (no frame size asked) the sets draw-0, draw-4, draw-5 differ.
"""
import world

CASE = world.case(0x6331D0, 775, 'CUIControlButtonInventoryRequesterItem', 'CUIControlButtonInventoryRequesterItem::Render')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'',
        'this.m_nRenderCount': 0,
    }},
    'draw-2': {'seed': 3, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 0,
        'this.m_resRef': b'',
        'this.m_nRenderCount': 1,
    }},
    'draw-3': {'seed': 13, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 2,
    }},
    'draw-4': {'seed': 16, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 2,
    }},
    'draw-5': {'seed': 27, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 0,
    }},
    'draw-6': {'seed': 4, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'draw-7': {'seed': 14, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
