"""0x6422D0 CScreenMap::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 26 of the 31
basic blocks of the original.
pgame-null pins chitin.m_pObjectGame = 0 (with arg0=0 and
m_nNumErrorButtons=2 to pass the 0x6422ef/0x6422f5 range gate) and
fires the pGame-NULL assertion at 0x642325 (push 0x70f).
The rest are dead `add esp,0x10` tails after the noreturn UtilAssert
0x780C00 bodies (0x642313, 0x64233A, 0x642387, 0x6423B6, 0x64241B).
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
    'pgame-null': {'seed': 20, 'set': {'chitin.m_pObjectGame': 0, 'arg0': 0, 'this.m_nNumErrorButtons': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
