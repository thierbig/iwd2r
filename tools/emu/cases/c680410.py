"""0x680410 CUIControlScrollBarStoreIdentify::OnPageUp, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module plus steering; they reach 14
of the 19 basic blocks of the original.
assert-10671 pins chitin.m_pEngineStore 0: the test at 0x68041E comes
before any deref, so the assert 10671 (0x29AF) arm at 0x680424 fires.
assert-10569 pins chitin.m_pObjectGame 0: engine is non-NULL so the
page-up change path (new top != m_nTopIdentifyItem at 0x4A4) runs,
stores the new top, calls 0x680720, passes the engine re-test at
0x6804A6, then pObjectGame tests NULL at 0x6804CE before its deref ->
assert 10569 (0x2949) at 0x6804D2.
Unreached: 0x680439/0x68048B/0x6804BF/0x6804E8 are dead add esp,0x10 tails
behind noreturn UtilAssert 0x780C00; 0x6804AA is the defensive engine
re-check arm -- the engine was already non-NULL at entry and nothing
in the harness clears it mid-run, so structurally unreachable.
"""
import world

CASE = world.case(0x680410, 248, 'CUIControlScrollBarStoreIdentify', 'CUIControlScrollBarStoreIdentify::OnPageUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 4},
    'assert-10671': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
    'assert-10569': {'seed': 1, 'set': {'chitin.m_pObjectGame': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
