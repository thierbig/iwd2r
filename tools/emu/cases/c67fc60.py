"""0x67FC60 CUIControlScrollBarStoreStore::OnScrollUp, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module plus steering; they reach 12
of the 17 basic blocks of the original.
assert-11315 pins chitin.m_pEngineStore 0: the test at 0x67FC6D comes
before any deref, so the assert 11315 (0x2853) arm at 0x67FC74 fires.
assert-11317 pins chitin.m_pObjectGame 0: the scroll-up change path
(m_nTopStoreItem > 0 so top-1 differs) runs, stores the new top, calls
0x680160, passes the engine re-test at 0x67FCE6, then pObjectGame
tests NULL at 0x67FD0E before its deref -> assert 11317 (0x2835) at
0x67FD12.
Unreached: 0x67FC89/0x67FCCB/0x67FCFF/0x67FD28/0x67FD28 are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00 (last one at 0x67FD28); 0x67FCEA is the defensive
engine re-check arm -- the engine was already non-NULL at entry and
nothing in the harness clears it mid-run, so structurally unreachable.
"""
import world

CASE = world.case(0x67FC60, 230, 'CUIControlScrollBarStoreStore', 'CUIControlScrollBarStoreStore::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 20,
    }},
    'draw-1': {'seed': 6, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 1,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 2,
        'chitin.m_pEngineStore.m_lStoreItems.count': 9,
    }},
    'assert-11315': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-11317': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopStoreItem': 1,
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
