"""0x5E86D0 CScreenCharacter::UpdateCharacterStatus, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 18 of the 22
basic blocks of the original.
No set reaches 0x5E87A3, 0x5E87AD, 0x5E87B4
(CScreenCharacter::OnCancelButtonClick), 0x5E87BB.
"""
import world

CASE = world.case(0x5E86D0, 269, 'CScreenCharacter', 'CScreenCharacter::UpdateCharacterStatus')

SETS = {
    'draw-0': {'seed': 3, 'set': {'arg0': 0}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 3, 'set': {'arg0': 0, 'this.m_lPopupStack.count': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
