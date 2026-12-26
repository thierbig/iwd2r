"""0x615B70 CScreenCreateChar::IsDoneButtonClickable, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 20 of the 57
basic blocks of the original.
No set reaches the assertion at 0x615DED. No set reaches 0x615BCF, 0x615C50,
0x615C64, 0x615C76, 0x615C9E, 0x615CB2, 0x615CC6, 0x615CE5
(CGameSprite::GetSpecialization), 0x615CEC, 0x615CF7
(CGameSprite::GetSpecialization), 0x615CFE, 0x615D11 (CUIPanel::GetControl),
0x615D1A, 0x615D26 and 20 further blocks.
"""
import world

CASE = world.case(0x615B70, 847, 'CScreenCreateChar', 'CScreenCreateChar::IsDoneButtonClickable')

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_lPopupStack.count': 2}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 4},
    'draw-6': {'seed': 21},
    'draw-7': {'seed': 25},
    'draw-8': {'seed': 7},
    'draw-9': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
