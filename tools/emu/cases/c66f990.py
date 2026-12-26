"""0x66F990 CScreenStart::sub_66F990, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 19 of the 21
basic blocks of the original.
No set reaches the assertion at 0x66F9B6. No set reaches 0x66F9CB.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
