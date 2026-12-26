"""0x640A70 CScreenMap::OnKeyDown, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 38 of the 63
basic blocks of the original.
No set reaches the assertions at 0x640BB8, 0x640BF2. No set reaches 0x640AA1
(CUIManager::OnKeyDown), 0x640AF4, 0x640AFE, 0x640C32, 0x640C41
(CBaldurEngine::OnLeftPanelButtonClick), 0x640C53, 0x640C55, 0x640C59
(CBaldurEngine::OnLeftPanelButtonClick), 0x640C6C, 0x640C6E
(CBaldurEngine::OnLeftPanelButtonClick), 0x640C80, 0x640C82, 0x640C86
(CBaldurEngine::OnLeftPanelButtonClick), 0x640C99 and 7 further blocks.
"""
import world

CASE = world.case(0x640A70, 631, 'CScreenMap', 'CScreenMap::OnKeyDown')

SETS = {
    'draw-0': {'seed': 13, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 83,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-1': {'seed': 4, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-2': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-3': {'seed': 12, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-4': {'seed': 15, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 54,
        'this.m_lPopupStack.n2.data.m_nID': 50,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-5': {'seed': 2, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-6': {'seed': 12, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-7': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 123,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-8': {'seed': 10, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 32,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-9': {'seed': 15, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 54,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-10': {'seed': 33, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-11': {'seed': 6, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 4,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
