"""0x615B70 CScreenCreateChar::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

16 sets, found by the search in that module; they reach 36 of the 57
basic blocks of the original.
No set reaches the assertions at 0x615BB9, 0x615DED. No set reaches 0x615BCF,
0x615C28, 0x615C2C, 0x615C9E, 0x615CB2, 0x615CF7
(CGameSprite::GetSpecialization), 0x615CFE, 0x615D11 (CUIPanel::GetControl),
0x615D1A, 0x615D26, 0x615D35, 0x615D42, 0x615D4B, 0x615D54 and 3 further
blocks.
"""
import world

CASE = world.case(0x615B70, 847, 'CScreenCreateChar', 'CScreenCreateChar::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 17, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 21,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 15,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
    'draw-1': {'seed': 3, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 26,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
    'draw-2': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 18,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-3': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 25,
        'this.m_lPopupStack.n1.data.m_nID': 24,
        'this.m_lPopupStack.n2.data.m_nID': 13,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-4': {'seed': 9, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 52,
        'this.m_lPopupStack.n1.data.m_nID': 55,
        'this.m_lPopupStack.n2.data.m_nID': 57,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
    'draw-5': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 7,
        'this.m_lPopupStack.n1.data.m_nID': 54,
        'this.m_lPopupStack.n2.data.m_nID': 57,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-6': {'seed': 15, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 15,
        'this.m_lPopupStack.n1.data.m_nID': 18,
        'this.m_lPopupStack.n2.data.m_nID': 54,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-7': {'seed': 16, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 20,
        'this.m_lPopupStack.n1.data.m_nID': 12,
        'this.m_lPopupStack.n2.data.m_nID': 23,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-8': {'seed': 18, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 3,
        'this.m_lPopupStack.n1.data.m_nID': 26,
        'this.m_lPopupStack.n2.data.m_nID': 11,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-9': {'seed': 21, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 6,
        'this.m_lPopupStack.n1.data.m_nID': 7,
        'this.m_lPopupStack.n2.data.m_nID': 22,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-10': {'seed': 22, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 2,
        'this.m_lPopupStack.n1.data.m_nID': 2,
        'this.m_lPopupStack.n2.data.m_nID': 29,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
    'draw-11': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-12': {'seed': 17, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 1,
        'this.m_lPopupStack.n1.data.m_nID': 4,
        'this.m_lPopupStack.n2.data.m_nID': 15,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
    'draw-13': {'seed': 11, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 55,
        'this.m_lPopupStack.n1.data.m_nID': 54,
        'this.m_lPopupStack.n2.data.m_nID': 57,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-14': {'seed': 1, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 21,
        'this.m_lPopupStack.n1.data.m_nID': 21,
        'this.m_lPopupStack.n2.data.m_nID': 14,
        'arg0.m_startTypeAI.m_nClass': 1,
    }},
    'draw-15': {'seed': 14, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_lPopupStack.n0.data.m_nID': 12,
        'this.m_lPopupStack.n1.data.m_nID': 1,
        'this.m_lPopupStack.n2.data.m_nID': 4,
        'arg0.m_startTypeAI.m_nClass': 11,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
