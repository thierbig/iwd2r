"""0x685610 CScreenWorld::CScreenWorld, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 112 of the 112
basic blocks of the original.
Every block is reached.

Left out: the vtable pointers at +0xEB8 and +0xECC (the two lists of
m_internalLoadedDialog). Ours are made inline and lie at our own address.

Without the fix (0x685D38, 0x686142: Print and Print Screen in the key table)
the sets draw-0, draw-1, draw-2 differ.
"""
import world

CASE = world.case(0x685610, 4049, 'CScreenWorld', 'CScreenWorld::CScreenWorld', real=('CKeyInfo::CKeyInfo',), skip=('this+0xeb5', 'this+0xeb8', 'this+0xeb9', 'this+0xeba', 'this+0xecc', 'this+0xece'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
