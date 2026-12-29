"""0x6765D0 CScreenStore::SetTopDrinkItem, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach all 5 basic
blocks of the original.  The draw sets hold 4 of them; assert-negative
drives the last one, the UTIL_ASSERT block at 0x6765ea (UtilAssert
0x780c00, __LINE__ arg 0xd8c = 3468): a negative nTopDrinkItem takes
the signed jl at 0x6765da on both sides (ours asserts before reading
m_pStore->m_nDrinks too, so the CStore* at +0x4e8 is never dereferenced).
"""
import world

CASE = world.case(0x6765D0, 62, 'CScreenStore', 'CScreenStore::SetTopDrinkItem')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 7},
    'assert-negative': {'seed': 0, 'set': {'arg0': -1}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
