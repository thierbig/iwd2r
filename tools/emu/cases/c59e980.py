"""0x59E980 CInfButtonArray::~CInfButtonArray, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 7 of the 17
basic blocks of the original.
No set reaches 0x59E9B8, 0x59E9BA, 0x59E9D6, 0x59E9E2, 0x59E9F9, 0x59EA06,
0x59EA3E, 0x59EA43, 0x59EA65, 0x59EA73.

Left out: the state stack, a std::deque in the original and a CList in ours.
"""
import world

CASE = world.case(0x59E980, 335, 'CInfButtonArray', 'CInfButtonArray::~CInfButtonArray')

SETS = {
    'draw-0': {'seed': 2},
    'draw-1': {'seed': 2, 'set': {'~CVidCell#4.ret': 2}},
    'draw-2': {'seed': 2, 'set': {'~CVidCell#10.ret': 4}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
