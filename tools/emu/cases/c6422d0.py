"""0x6422D0 CScreenMap::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 25 of the 31
basic blocks of the original.
No set reaches the assertion at 0x642325.
"""
import world

CASE = world.case(0x6422D0, 389, 'CScreenMap', 'CScreenMap::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 32},
    'draw-1': {'seed': 12},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 18, 'set': {'this.m_nErrorState': 1, 'arg0': 2}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 32, 'set': {'arg0': 3}},
    'draw-7': {'seed': 31},
    'draw-8': {'seed': 9, 'set': {'this.m_nNumErrorButtons': 2, 'this.m_nErrorState': 1, 'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
