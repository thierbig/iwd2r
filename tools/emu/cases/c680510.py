"""0x680510 CUIControlScrollBarStoreIdentify::OnPageDown, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 15 of the 21
basic blocks of the original.
engine-null fires 0x680528 (assert 0x29d7, m_pEngineStore NULL);
pgame-null fires 0x6805EB (assert 0x2949, pGame NULL) — it needs the
scroll pins too, else top==newTop early-exits to 0x68061B.
The 6 missed are dead: 0x68053D tail behind noreturn assert 0x780C00;
0x68058A/0x6805A0 range assert (0xd3b) unreachable by clamp
construction — newTop = min(max(nMax-6,0), min(arg,5)+top) is always
in [0, nMax]; 0x6805C4/0x6805D9 redundant engine re-check, nothing
writes m_pEngineStore between the checks; 0x680601 tail behind the
pGame assert.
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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
