"""0x61F720 CUIControlScrollBarCharGenHatedRace::OnScrollUp, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module plus steering; they reach 12
of the 17 basic blocks of the original.
assert-15224 pins chitin.m_pEngineCreateChar 0: the test at 0x61F72E
comes before any deref, so the assert 15224 (0x3B78) arm at 0x61F734
fires.
assert-15194 pins chitin.m_pObjectGame 0: the scroll-up change path
(m_nTopHatedRace > 0 so top-1 differs) runs, stores the new top, calls
0x61FBC0, passes the engine re-test at 0x61F7A3, then pObjectGame
tests NULL at 0x61F7CB before its deref -> assert 15194 (0x3B5A,
"pGame != NULL" per 0x8A76D0) at 0x61F7E0, inside the UpdateScrollBar
tail the original inlines after 0x61F7E8. Our side asserted
pCreateChar there (src fix) -- this set was a DIFF(assert) before the
src fix, EQUAL(assert) after.
Unreached: 0x61F749/0x61F788/0x61F7BC/0x61F7EC are dead add esp,0x10
tails behind noreturn UtilAssert 0x780C00; 0x61F7A7 is the defensive
engine re-check arm -- the engine was already non-NULL at entry and
nothing in the harness clears it mid-run, so structurally unreachable.
"""
import world

CASE = world.case(0x61F720, 222, 'CUIControlScrollBarCharGenHatedRace', 'CUIControlScrollBarCharGenHatedRace::OnScrollUp')

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 2}},
    'draw-1': {'seed': 4, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 30}},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1}},
    'draw-3': {'seed': 2, 'set': {'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1}},
    'assert-15224': {'seed': 0, 'set': {'chitin.m_pEngineCreateChar': 0}},
    'assert-15194': {'seed': 1, 'set': {
        'chitin.m_pEngineCreateChar.m_nTopHatedRace': 1,
        'chitin.m_pObjectGame': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
