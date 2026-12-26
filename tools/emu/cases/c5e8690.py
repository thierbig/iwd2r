"""0x5E8690 CScreenCharacter::CancelEngine, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 3 of the 9
basic blocks of the original.
No set reaches 0x5E8693, 0x5E869D, 0x5E86A4
(CScreenCharacter::OnCancelButtonClick), 0x5E86AB, 0x5E86B9
(CScreenCharacter::DismissPopup), 0x5E86C2.
"""
import world

CASE = world.case(0x5E8690, 62, 'CScreenCharacter', 'CScreenCharacter::CancelEngine')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-1': {'seed': 1, 'set': {'this.m_lPopupStack.count': 0}},
    'draw-2': {'seed': 2, 'set': {'this.m_lPopupStack.count': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
