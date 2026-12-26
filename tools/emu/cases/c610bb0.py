"""0x610BB0 CScreenCreateChar::OnCharacterImportItemSelect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 32 of the 40
basic blocks of the original.
No set reaches the assertions at 0x610C60, 0x610C87, 0x610CF3. No set reaches
0x610D5C.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
