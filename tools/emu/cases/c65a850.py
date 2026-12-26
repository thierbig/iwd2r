"""0x65A850 CScreenSave::~CScreenSave, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 8 of the 8
basic blocks of the original.
Every block is reached.

Left out: the bytes of the array that is destroyed.
"""
import world

CASE = world.case(0x65A850, 159, 'CScreenSave', 'CScreenSave::~CScreenSave', skip=('this+0x460', 'this+0x461', 'this+0x462', 'this+0x463', 'this+0x464', 'this+0x465', 'this+0x466', 'this+0x467', 'this+0x468', 'this+0x469', 'this+0x46a', 'this+0x46b', 'this+0x46c', 'this+0x46d', 'this+0x46e', 'this+0x46f'))

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
