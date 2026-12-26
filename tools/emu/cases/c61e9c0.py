"""0x61E9C0 CUIControlButtonCharGenColorChoice::OnLButtonClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 75
basic blocks of the original.
No set reaches the assertions at 0x61EBF9, 0x61ECEA. No set reaches 0x61EB1B
(CResRef::CResRef), 0x61EB24 (CResRef::operator=), 0x61EB37 (CResRef::CResRef),
0x61EB40 (CResRef::operator=), 0x61EB57, 0x61EB9E, 0x61EBB6, 0x61EBC8, 0x61EBD9
(C2DArray::Load), 0x61EBE7 (C2DArray::Demand), 0x61EBF0, 0x61EC11
(C2DArray::Find), 0x61EC25, 0x61EC2D and 32 further blocks.
"""
import world

CASE = world.case(0x61E9C0, 1130, 'CUIControlButtonCharGenColorChoice', 'CUIControlButtonCharGenColorChoice::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 0, 'set': {'GetDeny#0.ret': 5}},
    'draw-3': {'seed': 1, 'set': {'GetDeny#0.out2.m_animation.m_animation': 0}},
    'draw-4': {'seed': 3},
    'draw-5': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
