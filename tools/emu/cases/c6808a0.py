"""0x6808A0 CUIControlScrollBarStoreGroup::OnScrollDown, in a made-up world (tools/emu/world.py).

6 sets: the 4 search draws plus 'assert-null-store' (NULL pEngineStore,
fires the top UTIL_ASSERT at 6808b8) and 'neg-top' (m_nTopGroupItem = -3,
which the exe lets through to the inlined SetTopGroupItem assert at
680908 -- ours used to clamp it to 0 first, fixed in src).  Together
they reach 12 of the 16 basic blocks.  Still unreached: 6808cd, 68091e
and 680957 are the add esp,0x10 tails behind the noreturn UtilAssert;
680942 is the second pStore != NULL check of the inlined UpdateScrollBar
tail -- it re-reads the same chitin member nothing can NULL mid-call.
"""
import world

CASE = world.case(0x6808A0, 215, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScrollDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 0,
    }},
    'draw-1': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 0,
        'chitin.m_pEngineStore.m_lGroupItems.count': 7,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 5,
        'chitin.m_pEngineStore.m_lGroupItems.count': 7,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': 1,
        'chitin.m_pEngineStore.m_lGroupItems.count': 1,
    }},
    # NULL pEngineStore -> the UTIL_ASSERT at the top (6808b8/6808cd).
    'assert-null-store': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    # m_nTopGroupItem < 0: the exe computes
    #   min(m_nTopGroupItem + 1, max(nNumGroupItems - 6, 0))
    # (6808de-6808f8) and lets a negative result through to the inlined
    # SetTopGroupItem assert at 680908, while ours clamped it to 0 first.
    'neg-top': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopGroupItem': -3,
        'chitin.m_pEngineStore.m_lGroupItems.count': 7}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
