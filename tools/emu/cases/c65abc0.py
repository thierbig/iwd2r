"""0x65ABC0 CScreenSave::OnKeyDown, in a made-up world (tools/emu/world.py).

16 sets, found by the search in that module; they reach 57 of the 69
basic blocks of the original.
No set reaches 0x65ABE3, 0x65AD14, 0x65AD1E, 0x65ADE0, 0x65ADEA, 0x65ADEF,
0x65ADF7, 0x65AE01, 0x65AE06, 0x65AE1F (CScreenSave::UpdateMainPanel),
0x65AE38.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
