"""0x610BB0 CScreenCreateChar::OnCharacterImportItemSelect, in a made-up world (tools/emu/world.py).

9 sets: 6 found by the search in that module, 3 deeper sets added later.
They reach 35 of the 40 basic blocks of the original.
The assertions at 0x610C36 (6208 m_pCharacters), 0x610C60 (6212 GetPanel(20)),
0x610C87 (6214 GetControl(2)) and 0x610CF3 (6234 GetControl(4)) are each
fired by one set. The remaining misses 0x610C4C, 0x610C75, 0x610C9C and
0x610D08 are the add esp,0x10 tails behind the noreturn assert 0x780C00.
0x610D5C (xor eax,eax) is the null branch of the inlined GetTopPopup at
[this+0x53e]; the exe dereferences eax unconditionally at 0x610D62
(mov eax,[eax+0x20]), so a set reaching it faults and cannot be EQUAL.
"""
import world

CASE = world.case(0x610BB0, 521, 'CScreenCreateChar', 'CScreenCreateChar::OnCharacterImportItemSelect')

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1, 'GetDeny#0.ret': 5}},
    'draw-2': {'seed': 1, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 7, 'set': {'this.m_lPopupStack.count': 1, 'this.m_pCharacters': 0}},
    'draw-4': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 9, 'set': {'this.m_lPopupStack.count': 1}},
    'panel-null': {'seed': 7,
                   'set': {'this.m_lPopupStack.count': 1, 'this+0x30.GetPanel(0x14)': 0}},
    'text2-null': {'seed': 7,
                   'set': {'this.m_lPopupStack.count': 1,
                           'this+0x30.GetPanel(0x14).GetControl(0x2)': 0}},
    'text4-null': {'seed': 7,
                   'set': {'this.m_lPopupStack.count': 1,
                           'this+0x30.GetPanel(0x14).GetControl(0x4)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
