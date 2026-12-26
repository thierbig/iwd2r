"""0x6171A0 CScreenCreateChar::OnCancelButtonClick, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 46 of the 70
basic blocks of the original.
No set reaches the assertions at 0x61727C, 0x6173B1. No set reaches 0x6171F1
(CGameObjectArray::GetDeny), 0x617231, 0x61723A, 0x617247, 0x617258, 0x6172EB,
0x6173A9, 0x6173C9, 0x6173D3, 0x6173DA, 0x6173EF (CAIObjectType::Set), 0x617412
(CAIObjectType::Set), 0x61742F (CScreenCreateChar::DismissPopup), 0x61743B and
4 further blocks.
"""
import world

CASE = world.case(0x6171A0, 921, 'CScreenCreateChar', 'CScreenCreateChar::OnCancelButtonClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 15,
        'this.m_lPopupStack.n2.data.m_nID': 20,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-1': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 18,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-2': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 18,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-3': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-4': {'seed': 12, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 16,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n2.data.m_nID': 57,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-5': {'seed': 19, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 57,
        'this.m_lPopupStack.n2.data.m_nID': 26,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
    }},
    'draw-6': {'seed': 7, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 11,
        'this.m_lPopupStack.n1.data.m_nID': 20,
        'this.m_lPopupStack.n2.data.m_nID': 4,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-7': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
        'this.m_pCharacters': 0,
    }},
    'draw-8': {'seed': 526, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'this.m_lPopupStack.n0.data.m_nID': 21,
        'this.m_lPopupStack.n1.data.m_nID': 27,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
        'this.m_pCharacters': 0,
    }},
    'draw-9': {'seed': 20, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 18,
        'this.m_lPopupStack.n1.data.m_nID': 51,
        'this.m_lPopupStack.n2.data.m_nID': 55,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 0,
        'this.m_pPortraits': 0,
    }},
    'draw-10': {'seed': 8, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 17,
        'this.m_lPopupStack.n2.data.m_nID': 29,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
    }},
    'draw-11': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 17,
        'this.m_lPopupStack.n1.data.m_nID': 18,
        'this.m_lPopupStack.n2.data.m_nID': 2,
        'GetDeny#0.ret': 0,
        'this.m_bPickingDomainSpells': 1,
        'DismissPopup#0.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
