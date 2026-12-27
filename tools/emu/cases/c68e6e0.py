"""0x68E6E0 CScreenWorld::ReadyMovie, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 40 of the 40
basic blocks of the original. dawn/dusk/death pin the inlined network gate (chitin.cNetwork.m_bConnectionEstablished/.m_bIsHost = exe [chitin+0x1032]/[+0x1033]) to 0 so the single-player tail runs; arg1=1 drives 68e893/68e8b7, DEATH1 drives 68e8d9/68e8f0
"""
import world

CASE = world.case(0x68E6E0, 623, 'CScreenWorld', 'CScreenWorld::ReadyMovie')

SETS = {
    'draw-0': {'seed': 11, 'set': {'arg0': b'DEATH1'}, 'fix': {}},
    'draw-1': {'seed': 0, 'fix': {}},
    'draw-2': {'seed': 5, 'fix': {}},
    'draw-3': {'seed': 1, 'fix': {}},
    'draw-4': {'seed': 9, 'set': {'chitin.cNetwork.m_bIsHost': 0, 'arg1': 1, 'arg0': b'BGSUNRIS'}, 'fix': {}},
    'draw-5': {'seed': 10, 'set': {'chitin.cNetwork.m_bIsHost': 0, 'arg0': b'BGSUNSET'}, 'fix': {}},
    'draw-6': {'seed': 5, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-7': {'seed': 6, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
