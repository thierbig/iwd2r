"""0x61CAE0 CUIControlEditCharGen::OnEditReturn, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 11
basic blocks of the original.
No set reaches 0x61CB14 (CGameObjectArray::GetDeny).
"""
import world

CASE = world.case(0x61CAE0, 221, 'CUIControlEditCharGen', 'CUIControlEditCharGen::OnEditReturn')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 8},
    'draw-2': {'seed': 9},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
