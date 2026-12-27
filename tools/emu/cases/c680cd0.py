"""0x680CD0 CUIControlScrollBarStoreSpell::OnScrollUp, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module plus steering; they reach 12
of the 17 basic blocks of the original.
assert-11150 pins chitin.m_pEngineStore 0: the test at 0x680CDD comes
before any deref, so the assert 11150 (0x2B8E) arm at 0x680CE4 fires.
assert-11120 pins chitin.m_pObjectGame 0: the scroll-up change path
(m_nTopSpellItem > 0 so top-1 differs) runs, stores the new top, calls
0x6811D0, passes the engine re-test at 0x680D56, then pObjectGame
tests NULL at 0x680D7E before its deref -> assert 11120 (0x2B70) at
0x680D82.
Unreached: 0x680CF9/0x680D3B/0x680D6F/0x680D98 are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00; 0x680D5A is the defensive
engine re-check arm -- the engine was already non-NULL at entry and
nothing in the harness clears it mid-run, so structurally unreachable.
"""
import world

CASE = world.case(0x680CD0, 230, 'CUIControlScrollBarStoreSpell', 'CUIControlScrollBarStoreSpell::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 0,
    }},
    'draw-1': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 30,
        'chitin.m_pEngineStore.m_lSpellItems.count': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pEngineStore.m_lSpellItems.count': 20,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 2,
        'chitin.m_pEngineStore.m_lSpellItems.count': 9,
    }},
    'assert-11150': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-11120': {'seed': 1, 'set': {
        'chitin.m_pEngineStore.m_nTopSpellItem': 1,
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
