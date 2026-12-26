"""0x639160 CScreenKeymaps::HandleKeyDown, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 74 of the 121
basic blocks of the original.
No set reaches the assertion at 0x6391F5. No set reaches 0x639191, 0x63919B,
0x6391A0 (CScreenKeymaps::sub_639E70), 0x6391A7, 0x6391AC, 0x6391B4
(CScreenKeymaps::SelectKeymap), 0x6391BD (CScreenKeymaps::sub_63A660),
0x6391D7, 0x6391DC, 0x63920D, 0x63922C, 0x63927D, 0x63929A, 0x63929C
(CInfGame::SetKey) and 31 further blocks.

Without the fix (commit ab9ad646a) the set draw-5 differs.
"""
import world

CASE = world.case(0x639160, 1415, 'CScreenKeymaps', 'CScreenKeymaps::HandleKeyDown', real=('CInfGame::sub_5A97D0', 'CInfGame::sub_5A9780'))

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'arg0': 75,
        'this.m_pKeymap[23]': 75,
        'this.m_bSystemKeyCtrl': 1,
    }},
    'draw-1': {'seed': 9, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-2': {'seed': 24, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-3': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-4': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-5': {'seed': 22, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-6': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 0,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'OnKeyDown#0.ret': 0,
        'this.m_nSelectedKeymapIndex': 4294967294,
    }},
    'draw-7': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0, 'this.m_lPopupStack.n0.data.m_nID': 1}},
    'draw-8': {'seed': 2, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
