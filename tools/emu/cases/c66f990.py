"""0x66F990 CScreenStart::sub_66F990, in a made-up world (tools/emu/world.py).

8 sets: 6 found by the search, 2 written by hand; together they reach 20 of the 21
basic blocks of the original.
draw-0..5 (search): the four arms (auto start x cache size), each with its own calls.
no-connection (hand): chitin.m_pEngineConnection is NULL; the assert 0x4B8 (line 1208)
fires on both sides (UtilAssert 0x780C00 at 0x66F9C6).
negative-cache (hand): m_nCacheSize = -1 takes the error arm on both sides: the compare
at 0x66F9ED is signed (jge), as ours compares two ints.
No set reaches 0x66F9CB: the reload of g_pBaldurChitin behind the assert, which does
not return.
"""
import world

CASE = world.case(0x66F990, 244, 'CScreenStart', 'CScreenStart::sub_66F990')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': 1000,
    }},
    'draw-1': {'seed': 5, 'set': {
        'chitin.m_bIsAutoStarting': 0,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': 140000000,
    }},
    'draw-2': {'seed': 10, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': 140000000,
    }},
    'draw-3': {'seed': 0, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 0,
        'chitin.cDimm.cResCache.m_nCacheSize': 1000,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 15, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': 1000,
    }},
    'draw-5': {'seed': 17, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': 1000,
    }},
    'no-connection': {'seed': 0, 'set': {'chitin.m_pEngineConnection': 0}},
    'negative-cache': {'seed': 0, 'set': {
        'chitin.m_bIsAutoStarting': 1,
        'chitin.field_130': 1,
        'chitin.cDimm.cResCache.m_nCacheSize': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
