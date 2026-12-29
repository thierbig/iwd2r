"""0x676590 CScreenStore::SetTopSpellItem, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach all 5 basic
blocks of the original.  The draw sets hold 4 of them; assert-negative
drives the last one, the UTIL_ASSERT block at 0x6765a4 (UtilAssert
0x780c00, __LINE__ arg 0xd71 = 3441): a negative nTopSpellItem takes
the signed jl at 0x67659a on both sides.  The in-range arm compares
against [esi+0x494] = m_lSpellItems (+0x488) + 0xc = the inlined
GetCount()'s m_nCount - ours inlines m_lSpellItems.GetCount() the
same way (src/CScreenStore.cpp:2313).
"""
import world

CASE = world.case(0x676590, 56, 'CScreenStore', 'CScreenStore::SetTopSpellItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 4},
    'assert-negative': {'seed': 0, 'set': {'arg0': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
