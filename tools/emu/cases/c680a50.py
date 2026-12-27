"""0x680A50 CUIControlScrollBarStoreGroup::OnPageDown, in a made-up world (tools/emu/world.py).

6 sets: the 4 search draws plus 'assert-null-store' (NULL pEngineStore,
fires the top UTIL_ASSERT at 680a68) and 'neg-top' (m_nTopGroupItem = -3,
which the exe lets through to the inlined SetTopGroupItem assert at
680ac5 -- ours used to clamp it to 0 first, fixed in src).  Together
they reach 14 of the 18 basic blocks.  Still unreached: 680a7d, 680adb
and 680b14 are the add esp,0x10 tails behind the noreturn UtilAssert;
680aff is the second pStore != NULL check of the inlined UpdateScrollBar
tail -- it re-reads the same chitin member nothing can NULL mid-call.
"""
import world

CASE = world.case(0x680A50, 230, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnPageDown')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 7},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    # NULL pEngineStore -> the UTIL_ASSERT at the top (680a68/680a7d).
    'assert-null-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    # m_nTopGroupItem < 0: the exe computes
    #   min(m_nTopGroupItem + nStep, max(nNumGroupItems - 6, 0))
    # (680a9c-680ab5) and lets a negative result through to the inlined
    # SetTopGroupItem assert at 680ac5, while ours clamped it to 0 first.
    'neg-top': {'seed': 0, 'set': {
        'arg0': 1, 'chitin.m_pEngineStore.m_nTopGroupItem': -3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
