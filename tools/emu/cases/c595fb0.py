"""0x595FB0 CInfButtonArray::sub_595FB0, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 10 of the 13
basic blocks of the original.
No set reaches the assertion at 0x595FBE. No set reaches 0x596015.
"""
import world

CASE = world.case(0x595FB0, 129, 'CInfButtonArray', 'CInfButtonArray::sub_595FB0')

SETS = {
    'draw-0': {'seed': 1, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-1': {'seed': 2, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-2': {'seed': 3, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
