"""0x611900 CScreenCreateChar::OnCharacterExportItemSelect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 41
basic blocks of the original.
No set reaches the assertions at 0x611999, 0x6119C0, 0x611A2F. No set reaches
0x611AA6.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
