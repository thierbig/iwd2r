"""0x636530 CScreenJournal::OnKeyDown, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module; they reach 63 of the 90
basic blocks of the original.
No set reaches the assertions at 0x636798, 0x6367D3. No set reaches 0x636561
(CUIManager::OnKeyDown), 0x63660B, 0x636615, 0x636637, 0x63664B, 0x636813,
0x636822 (CBaldurEngine::OnLeftPanelButtonClick), 0x636835, 0x636837, 0x63683B
(CBaldurEngine::OnLeftPanelButtonClick), 0x63684E, 0x636850
(CBaldurEngine::OnLeftPanelButtonClick), 0x636863, 0x636865 and 9 further
blocks.
"""
import world

CASE = world.case(0x636530, 921, 'CScreenJournal', 'CScreenJournal::OnKeyDown')

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 13,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-1': {'seed': 2, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 32,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'draw-2': {'seed': 34, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 34,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-3': {'seed': 21, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'this.m_lPopupStack.n2.data.m_nID': 9,
        'this.m_lPopupStack.count': 0,
    }},
    'draw-4': {'seed': 37, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 27,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-5': {'seed': 11, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'this.m_lPopupStack.n2.data.m_nID': 6,
    }},
    'draw-6': {'seed': 13, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 49,
        'this.m_lPopupStack.n2.data.m_nID': 9,
    }},
    'draw-7': {'seed': 17, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 65,
        'this.m_lPopupStack.n2.data.m_nID': 7,
    }},
    'draw-8': {'seed': 31, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 83,
        'this.m_lPopupStack.n2.data.m_nID': 5,
    }},
    'draw-9': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 9,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
    'draw-10': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 32,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'draw-11': {'seed': 6, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 73,
        'this.m_lPopupStack.n2.data.m_nID': 9,
    }},
    'draw-12': {'seed': 21, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 33,
        'this.m_lPopupStack.n2.data.m_nID': 9,
    }},
    'draw-13': {'seed': 0, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 49,
        'this.m_lPopupStack.n2.data.m_nID': 8,
    }},
    'draw-14': {'seed': 11, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 34,
        'this.m_lPopupStack.n2.data.m_nID': 6,
    }},
    'draw-15': {'seed': 20, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 44,
        'this.m_lPopupStack.n2.data.m_nID': 3,
    }},
    'draw-16': {'seed': 1, 'set': {
        'OnKeyDown#0.ret': 0,
        'arg0': 1,
        'this.m_pVirtualKeysFlags[0]': 32,
        'this.m_lPopupStack.n2.data.m_nID': 50,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
