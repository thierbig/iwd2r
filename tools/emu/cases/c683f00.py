"""0x683F00 CUIControlButtonStoreRequesterItem::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 38 of the 40
basic blocks of the original.

res-null (`GetResObject#0.ret`: 0) loads no cell, so vcIcon.GetRes() is
NULL and the __LINE__ 13249 assertion (id 0x33c1) fires at 0x684053;
because the exe then takes the res==NULL branch of its inlined
SequenceSet/FrameSet pair, it also reaches 0x68402E on the way.
vidmode-null (`chitin.pActiveEngine`: 0) makes the inlined
GetCurrentVideoMode hand back NULL and the __LINE__ 13250 assertion
(id 0x33c2) fires at 0x684071. The exe inlines both helpers, so no stub
ret can be pinned for them -- `GetCurrentVideoMode#0.ret` is a silent
no-op; the member path through chitin is what binds.

Left: 0x683FBF (the ternary arm for a NULL [eax+4] at 0x683FB2) and the
dead `add esp,0x10` tails 0x684068/0x684086 after the noreturn
UtilAssert 0x780C00 bodies.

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
    'res-null': {'seed': 41, 'set': {
        'GetResObject#0.ret': 0,
        'GetResObject#1.ret': 0,
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
    'vidmode-null': {'seed': 42, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCellHeader*',
        'chitin.pActiveEngine': 0,
        'this.m_bActive': 1,
        'this.m_resRef': b'00TEST01',
        'this.m_nRenderCount': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
