"""0x65ABC0 CScreenSave::OnKeyDown, in a made-up world (tools/emu/world.py).

22 sets: 16 found by the search in that module, 6 hand-steered; they reach
66 of the 69 basic blocks of the original.
Hand-steered: arg0 = 2 reaches the loop head 0x65ABE3 (iteration i reads
m_pVirtualKeysFlags[i]); arg0 = 0 reaches the epilogue 0x65AE38; key 36
(0x24) reaches the scroll-to-top arm 0x65ADE0 (popup closed -> 0x65ADEF,
popup open -> 0x65ADEA) and key 35 (0x23) the scroll-to-bottom arm
0x65ADF7 (0x65AE06 clamps [this+0x458]-5 at 0, popup open -> 0x65AE01);
both arms fall into 0x65AE1F (call CScreenSave::UpdateMainPanel).
The three blocks no set reaches are dead in the original itself:
0x65AC41 is the add esp,0x10 after the call to UtilAssert (0x780c00,
reached from the [esi+0x45c] > 3 guard at 0x65AC0E), which never returns;
the jump table at 0x65AE50/0x65AE74 maps key 44 (0x2c) to the arm
0x65ACF4, and when the manager global ds:0x8cf6dc field +0x3c4 is NULL
that arm dereferences the null pointer (0x65AD14 xor ecx,ecx;
mov eax,[ecx]; call [eax+0xec]) - a crash in the original itself, so
0x65AD14/0x65AD1E are unreachable as EQUAL.
"""
import world

CASE = world.case(0x65ABC0, 637, 'CScreenSave', 'CScreenSave::OnKeyDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-1': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-2': {'seed': 4, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-3': {'seed': 7, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 38,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-4': {'seed': 8, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-5': {'seed': 16, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 34,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-6': {'seed': 13, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-7': {'seed': 20, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-8': {'seed': 4, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-9': {'seed': 9, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 38,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-10': {'seed': 18, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-11': {'seed': 19, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 34,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-12': {'seed': 20, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-13': {'seed': 29, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 3,
    }},
    'draw-14': {'seed': 2, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-15': {'seed': 10, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'this.m_lPopupStack.count': 0,
    }},
    # loop head 0x65ABE3 needs a second iteration; iteration i reads
    # m_pVirtualKeysFlags[i].
    'loop-twice': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 2,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_pVirtualKeysFlags[1]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 0,
    }},
    # key 36 (0x24): scroll-to-top arm 0x65ADE0; popup closed -> 0x65ADEF
    # (index = 0) -> 0x65AE1F UpdateMainPanel.
    'scroll-home': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 36,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 0,
    }},
    # popup open -> the guard 0x65ADEA.
    'scroll-home-popup': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 36,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 3,
    }},
    # key 35 (0x23): scroll-to-bottom arm 0x65ADF7; popup closed ->
    # 0x65AE06 (clamp [this+0x458]-5 at 0) -> 0x65AE1F.
    'scroll-end': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 35,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 0,
    }},
    # popup open -> the guard 0x65AE01.
    'scroll-end-popup': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 35,
        'this.m_lPopupStack.n2.data.m_nID': 1,
        'this.m_lPopupStack.count': 3,
    }},
    # arg0 = 0 -> the early-exit epilogue 0x65AE38.
    'arg-zero': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 0,
        'this.m_pVirtualKeysFlags[0]': 40,
        'this.m_lPopupStack.n2.data.m_nID': 3,
        'this.m_lPopupStack.count': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
