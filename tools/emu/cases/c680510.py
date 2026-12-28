"""0x680510 CUIControlScrollBarStoreIdentify::OnPageDown, in a made-up world (tools/emu/world.py).

8 sets, 7 found by the search in that module + neg-top (hand-added);
they reach 16 of the 21 basic blocks of the original.
engine-null fires 0x680528 (assert 0x29d7, m_pEngineStore NULL);
pgame-null fires 0x6805EB (assert 0x2949, pGame NULL) — it needs the
scroll pins too, else top==newTop early-exits to 0x68061B.
neg-top pins m_nTopIdentifyItem = -2 with arg0 = 1: the exe computes
newTop = min(top + nStep, max(nCount - 6, 0)) (0x68055A..0x680578
clamp the BOUND, not the result), so -1 survives the min and the
inlined SetTopIdentifyItem range assert fires (0x680582 jl -> 0x68058A,
__LINE__ 3387).  This set was a DIFF before the src fix (ours clamped
the RESULT to 0 and silently called SetTopIdentifyItem(0)); now ours
computes -1 too and its out-of-line SetTopIdentifyItem asserts at the
same line.
The 5 missed are dead: 0x68053D tail behind noreturn assert 0x780C00;
0x6805A0 tail behind the inlined range assert; 0x6805C4/0x6805D9
redundant engine re-check, nothing writes m_pEngineStore between the
checks; 0x680601 tail behind the pGame assert.
"""
import world

CASE = world.case(0x680510, 275, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnPageDown')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
    }},
    'draw-2': {'seed': 2, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 5,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
    }},
    'draw-4': {'seed': 4, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 30,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 1,
    }},
    'engine-null': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'pgame-null': {'seed': 0, 'set': {
        'arg0': 8,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 0,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
        'chitin.m_pObjectGame': 0,
    }},
    # 0x68058A: with top = -2 and nStep = 1 the sum -1 survives the exe's
    # min(top + nStep, max(nCount - 6, 0)) and the inlined SetTopIdentifyItem
    # assert (__LINE__ 3387) fires.  Was a DIFF until the src fix aligned our
    # clamp order with 0x68055A..0x680578.
    'neg-top': {'seed': 0, 'set': {
        'arg0': 1,
        'chitin.m_pEngineStore.m_nTopIdentifyItem': 0xFFFFFFFE,
        'chitin.m_pEngineStore.m_lIdentifyItems.count': 20,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
