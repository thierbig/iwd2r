"""0x66F320 CScreenStart::OnKeyDown, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 22 of the 44
basic blocks of the original.  The m_pVirtualKeysFlags pins do not bind
(seeded arrays drive the key byte); draw-9 loops 34 key flags, the shape
that showed the packed-layout DIFF before CScreenStart became
#pragma pack(2) like the exe.
No set reaches 0x66F343 (CUIManager::OnKeyDown), 0x66F38D, 0x66F40D, 0x66F44E,
0x66F46A.
"""
import world

CASE = world.case(0x66F320, 334, 'CScreenStart', 'CScreenStart::OnKeyDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 27,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
    'draw-1': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 13,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
    'draw-2': {'seed': 2, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 27,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
    'draw-3': {'seed': 14, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 44,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
    'draw-4': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 13,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-5': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 27,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-6': {'seed': 5, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 9,
        'this.m_lPopupStack.n2.data.m_nID': 2,
    }},
    'draw-7': {'seed': 6, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 27,
        'this.m_lPopupStack.n2.data.m_nID': 2,
    }},
    'draw-8': {'seed': 10, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags': 9,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-9': {'seed': 5, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 34,
        'this.m_pVirtualKeysFlags': 27,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
