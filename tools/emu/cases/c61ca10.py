"""0x61CA10 CUIControlEditCharGen::OnKeyDown, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 14
basic blocks of the original.
No set reaches the assertion at 0x61CA2F. No set reaches 0x61CA4D
(CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x61CA10, 199, 'CUIControlEditCharGen', 'CUIControlEditCharGen::OnKeyDown')

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 8, 'set': {'this.m_nID': 7, 'this.m_pPanel.m_nID': 8}},
    'draw-2': {'seed': 8, 'set': {'OnKeyDown#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
