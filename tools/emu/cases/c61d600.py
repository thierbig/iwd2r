"""0x61D600 CUIControlButtonCharGenAppearanceRight::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 28 of the 32
basic blocks of the original.
No set reaches the assertion at 0x61D638. No set reaches 0x61D657
(CGameObjectArray::GetDeny), 0x61D6E7.
"""
import world

CASE = world.case(0x61D600, 532, 'CUIControlButtonCharGenAppearanceRight', 'CUIControlButtonCharGenAppearanceRight::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nGender': 2}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 19},
    'draw-4': {'seed': 20},
    'draw-5': {'seed': 22},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
