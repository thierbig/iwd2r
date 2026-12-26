"""0x6866C0 CScreenWorld::~CScreenWorld, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 31 of the 32
basic blocks of the original.
No set reaches 0x68675E.

Left out: the bytes of the two arrays that are destroyed.
"""
import world

CASE = world.case(0x6866C0, 429, 'CScreenWorld', 'CScreenWorld::~CScreenWorld', skip=('this+0xeb8', 'this+0xeb9', 'this+0xeba', 'this+0xebb', 'this+0xebc', 'this+0xebd', 'this+0xebe', 'this+0xebf', 'this+0xec0', 'this+0xec1', 'this+0xec2', 'this+0xec3', 'this+0xec4', 'this+0xec5', 'this+0xec6', 'this+0xec7', 'this+0xecc', 'this+0xecd', 'this+0xece', 'this+0xecf', 'this+0xed0', 'this+0xed1', 'this+0xed2', 'this+0xed3', 'this+0xed4', 'this+0xed5', 'this+0xed6', 'this+0xed7', 'this+0xed8', 'this+0xed9', 'this+0xeda', 'this+0xedb'))

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_deathSoundList.n2.data.m_pTrigger': 0}},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 5},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
