"""0x615B70 CScreenCreateChar::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

25 sets: 16 from the search in that module, 9 steered by hand; they reach
53 of the 57 basic blocks of the original, all EQUAL (4 fire asserts).
Steered: empty stack (count 0) fires the assert-8840 at 0x615BB9; m_nID 16
and 17 (m_nExtraSpells), 5 (GetControl(2)/GetText/TrimLeft/TrimRight),
19, 12 with startTypeAI.m_nClass 3 (the CLERIC branch 0x615CF7), 8
(m_nRace, 0x615C2C) and the unknown m_nID 9 fire the assert-8975 default
(0x615E60); m_nID 21 with GetControl(0x7) pinned to 0 fires the
assert-8960 at 0x615DED.
The 4 blocks never reached, 0x615BCF, 0x615E02, 0x615E76, 0x615E79, are
the add esp,0x10 / xor esi,esi tails immediately behind the noreturn
UtilAssert 0x780C00 calls at 0x615BC4, 0x615DFD, 0x615E71 — dead by
construction.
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
    'null-popup-8840': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}, 'fix': {}},
    'case-16': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 16}, 'fix': {}},
    'case-17': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 17}, 'fix': {}},
    'case-12-cleric': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 12,
                                          'arg0.m_startTypeAI.m_nClass': 3}, 'fix': {}},
    'case-5': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 5}, 'fix': {}},
    'case-19': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 19}, 'fix': {}},
    'default-8975': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 9}, 'fix': {}},
    'case-8': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 8}, 'fix': {}},
    'case-21-null': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1, 'this.m_lPopupStack.n0.data.m_nID': 21,
                                        'this.m_lPopupStack.n0.data.GetControl(0x7)': 0}, 'fix': {}},
}



def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
