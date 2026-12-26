"""0x67DD30 CScreenStore::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 24 of the 32
basic blocks of the original.
No set reaches the assertions at 0x67DD84, 0x67DE3F.
"""
import world

CASE = world.case(0x67DD30, 364, 'CScreenStore', 'CScreenStore::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 9, 'set': {'this.m_nErrorState': 2}},
    'draw-1': {'seed': 18},
    'draw-2': {'seed': 14, 'set': {'this.m_nErrorState': 1}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 14, 'set': {'this.m_nErrorState': 2}},
    'draw-7': {'seed': 9, 'set': {'this.m_nErrorState': 0}},
    'draw-8': {'seed': 12, 'set': {'this.m_nErrorState': 0, 'this.m_nNumErrorButtons': 5}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
