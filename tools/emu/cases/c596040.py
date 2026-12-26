"""0x596040 CInfButtonArray::sub_596040, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 11 of the 16
basic blocks of the original.
No set reaches the assertion at 0x59604E. No set reaches 0x5960AF, 0x5960B9,
0x5960C6.
"""
import world

CASE = world.case(0x596040, 160, 'CInfButtonArray', 'CInfButtonArray::sub_596040')

SETS = {
    'draw-0': {'seed': 6, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-1': {'seed': 0, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-2': {'seed': 1, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
