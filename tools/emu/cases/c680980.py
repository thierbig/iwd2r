"""0x680980 CUIControlScrollBarStoreGroup::OnPageUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 12 of the 16
basic blocks of the original.
assert-nostore fires the __LINE__ 10945 assert at 0x680994 (m_pEngineStore
NULL). Missed: 0x6809A9, 0x6809F7, 0x680A2B are dead `add esp,0x10` tails
behind the noreturn UtilAssert 0x780C00; 0x680A16 is the UpdateScrollBar
assert (inlined here, __LINE__ 10844) re-checking the same global the
entry assert already proved non-NULL -- nothing between the two reads can
null it, so it is structurally dead in this world.
"""
import world

CASE = world.case(0x680980, 203, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnPageUp')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 4},
    'assert-nostore': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
