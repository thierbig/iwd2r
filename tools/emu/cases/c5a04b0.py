"""0x5A04B0 CInfGame::CachingRequirements, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 88 of the 97
basic blocks of the original.
"""
import world

CASE = world.case(0x5A04B0, 1181, 'CInfGame', 'CInfGame::CachingRequirements', real=('CCreatureFile::ReleaseData',), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 16, 'set': {'Find#0.ret': 1}},
    'draw-1': {'seed': 3, 'set': {'Find#0.ret': 1}},
    'draw-2': {'seed': 16, 'set': {'Find#0.ret': 1, 'GetResFilePtr#6.ret': 0}},
    'draw-3': {'seed': 1, 'set': {'Find#0.ret': 1}},
    'draw-4': {'seed': 3, 'set': {'Find#0.ret': 1, 'GetResObject#0.ret': 0}},
    'draw-5': {'seed': 1, 'set': {'Find#0.ret': 1, 'GetResFilePtr#0.ret': 0}},
    'draw-6': {'seed': 16, 'set': {'Find#0.ret': 1, 'GetData#0.ret': 0}},
    'draw-7': {'seed': 1, 'set': {'Find#0.ret': 1, 'chitin.cNetwork.m_bConnectionEstablished': 1}},
    'draw-8': {'seed': 18, 'set': {'Find#0.ret': 1}},
    'draw-9': {'seed': 5, 'set': {'Find#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
