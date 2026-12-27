"""0x660B90 CScreenSinglePlayer::OnKeyDown, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 30 of the 34
basic blocks of the original.
pgame-null (`chitin.m_pObjectGame: 0`) fires the pGame-NULL assertion
at 0x660BA2 (push 0x210); engine-null (`chitin.pActiveEngine: 0`,
chitin+0x3C4) drives the key-repeat scan into the loop body at
0x660BD8 (byte flag read + CUIManager::OnKeyDown 0x4D4510 call).
0x660CA3 (`xor ecx,ecx`) stays missed: it needs CUIManager::OnKeyDown
to return 0 AND a key-flag switch arm (0x660BEC..0x660C94) to fall
through to the pActiveEngine load while it is NULL; no set routes a
key arm there.
The rest are the dead `add esp,0x10` tails 0x660BB8/0x660C48 and the
fall-through epilogue 0x660CB8.
"""
import world

CASE = world.case(0x660B90, 300, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnKeyDown')

SETS = {
    'draw-0': {'seed': 494, 'set': {
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.count': 0,
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.field_45C': 2,
    }},
    'draw-1': {'seed': 6, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 5,
        'this.m_lPopupStack.count': 3,
        'this.field_45C': 3,
    }},
    'draw-2': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'this.m_lPopupStack.n2.data.m_nID': 8,
        'this.m_lPopupStack.count': 0,
        'this.field_45C': 2,
    }},
    'draw-3': {'seed': 5, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.count': 1,
        'this.field_45C': 2,
    }},
    'draw-4': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.count': 0,
        'this.field_45C': 3,
    }},
    'draw-5': {'seed': 3, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'this.m_lPopupStack.n2.data.m_nID': 6,
        'this.m_lPopupStack.count': 1,
        'this.field_45C': 2,
    }},
    'draw-6': {'seed': 19, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 7,
        'this.m_lPopupStack.count': 0,
        'this.field_45C': 3,
    }},
    'draw-7': {'seed': 8, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 8,
        'this.m_lPopupStack.count': 3,
        'this.field_45C': 2,
    }},
    'draw-8': {'seed': 10, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 1,
        'this.field_45C': 3,
    }},
    'pgame-null': {'seed': 44, 'set': {'chitin.m_pObjectGame': 0}},
    'engine-null': {'seed': 45, 'set': {'chitin.pActiveEngine': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
