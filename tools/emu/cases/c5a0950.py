"""0x5A0950 CInfGame::CacheResFileWithResource, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 121 of the 130
basic blocks of the original. with a negative count the original looks a file id up once more and leaves
"""
import world

CASE = world.case(0x5A0950, 1532, 'CInfGame', 'CInfGame::CacheResFileWithResource', real=('CCreatureFile::ReleaseData',), skip=('CDimm::GetResFileID',), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 18, 'set': {'Find#0.ret': 1}},
    'draw-1': {'seed': 3, 'set': {'Find#0.ret': 1}},
    'draw-2': {'seed': 16, 'set': {'Find#0.ret': 1, 'GetResFilePtr#3.ret': 0}},
    'draw-3': {'seed': 7, 'set': {'Find#0.ret': 1}},
    'draw-4': {'seed': 0, 'set': {'Find#0.ret': 1, 'GetResObject#0.ret': 0}},
    'draw-5': {'seed': 1, 'set': {'Find#0.ret': 1, 'GetResFilePtr#0.ret': 0}},
    'draw-6': {'seed': 18, 'set': {
        'Find#0.ret': 1,
        'chitin.m_pObjectGame.m_ruleTables.m_tAreaLinkageCaching.m_nSizeX': 1,
    }},
    'draw-7': {'seed': 25, 'set': {'Find#0.ret': 1}},
    'draw-8': {'seed': 16, 'set': {'Find#0.ret': 1}},
    'draw-9': {'seed': 5, 'set': {'Find#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
