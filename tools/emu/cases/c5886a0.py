"""0x5886A0 CInfButtonArray::sub_5886A0, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 12 of the 12
basic blocks of the original.
Every block is reached.

Left out: the action goes by value, and one padding dword of it differs.
"""
import world

CASE = world.case(0x5886A0, 192, None, 'CInfButtonArray::sub_5886A0')

SETS = {
    'draw-0': {'seed': 1, 'set': {'GetDeny#0.ret': 5}},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
