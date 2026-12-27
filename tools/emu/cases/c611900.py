"""0x611900 CScreenCreateChar::OnCharacterExportItemSelect, in a made-up world (tools/emu/world.py).

9 sets; they reach 35 of the 41 basic blocks of the original. The three
*-null sets null the panel 21 / text / edit receivers and fire the
assertions at 0x611999, 0x6119C0, 0x611A2F (EQUAL(assert)).

The 6 misses are unreachable: 0x611986, 0x6119AE, 0x6119D5, 0x611A44,
0x611A74 are the `add esp` tails behind the noreturn UtilAssert calls;
0x611AA6 is the GetTopPopup()==NULL arm (`xor eax,eax`) and the original
faults right after it at 0x611AAC (`mov edx,[eax+0x20]` with eax=0), so
no set can both reach it and record a non-NULL verdict.
"""
import world

CASE = world.case(0x611900, 488, 'CScreenCreateChar', 'CScreenCreateChar::OnCharacterExportItemSelect')

SETS = {
    'draw-0': {'seed': 7, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-1': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this.m_pCharacters': 0,
        'GetDeny#0.ret': 5,
    }},
    'draw-2': {'seed': 0, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-3': {'seed': 3, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-4': {'seed': 8, 'set': {'this.m_lPopupStack.count': 1}},
    'draw-5': {'seed': 13, 'set': {'this.m_lPopupStack.count': 1}},
    'panel-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x15)': 0,
    }},
    'text-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x15).GetControl(0x2)': 0,
    }},
    'edit-null': {'seed': 0, 'set': {
        'this.m_lPopupStack.count': 1,
        'this+0x30.GetPanel(0x15).GetControl(0x7)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
