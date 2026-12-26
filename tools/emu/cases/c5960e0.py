"""0x5960E0 CInfButtonArray::sub_5960E0, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 9 of the 10
basic blocks of the original.
No set reaches 0x596114 (CGameObjectArray::GetShare).
"""
import world

CASE = world.case(0x5960E0, 187, 'CInfButtonArray', 'CInfButtonArray::sub_5960E0')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
