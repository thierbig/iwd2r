"""0x63B370 CScreenLoad::~CScreenLoad, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.

Left out: the bytes of the array that is destroyed.
"""
import world

CASE = world.case(0x63B370, 159, 'CScreenLoad', 'CScreenLoad::~CScreenLoad', skip=('this+0x1d2', 'this+0x1d3', 'this+0x1d4', 'this+0x1d5', 'this+0x1d6', 'this+0x1d7', 'this+0x1d8', 'this+0x1d9', 'this+0x1da', 'this+0x1db', 'this+0x1dc', 'this+0x1dd', 'this+0x1de', 'this+0x1df', 'this+0x1e0', 'this+0x1e1'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
