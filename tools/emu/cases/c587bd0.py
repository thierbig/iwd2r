"""0x587BD0 CInfButtonArray::sub_587BD0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 10 of the 10
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x587BD0, 77, None, 'CInfButtonArray::sub_587BD0')

SETS = {
    'draw-0': {'seed': 2, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-1': {'seed': 0, 'set': {'static CInfButtonArray::dword_8E6820': 0}},
    'draw-2': {'seed': 6, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
    'draw-3': {'seed': 13, 'set': {'static CInfButtonArray::dword_8E6820': '&bl:CGameButtonList'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
