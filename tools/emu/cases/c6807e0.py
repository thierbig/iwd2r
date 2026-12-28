"""0x6807E0 CUIControlScrollBarStoreGroup::OnScrollUp, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 10 of the 14
basic blocks of the original.
assert-nostore (chitin.m_pEngineStore: 0) fires the __LINE__ 10873
assert at 0x6807F4.
The other four missed blocks are unreachable by construction:
0x680809, 0x680847, 0x68087B are the dead `add esp, 0x10` tails behind
the noreturn UtilAssert (0x780C00) calls; 0x680831's `jl` arm is the
inlined SetTopGroupItem __LINE__ 3360 assert, dead because the call
site clamps nNewTopGroupItem to max(top - 1, 0) (CScreenStore.cpp
OnScrollUp) so it can never be negative; 0x680866 is the
UpdateScrollBar-inlined __LINE__ 10844 assert re-checking the same
g_pBaldurChitin->m_pEngineStore the entry assert already proved
non-NULL (nothing between the two reads can null it).
"""
import world

CASE = world.case(0x6807E0, 185, 'CUIControlScrollBarStoreGroup', 'CUIControlScrollBarStoreGroup::OnScrollUp')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 8},
    'draw-3': {'seed': 10},
    'assert-nostore': {'seed': 0, 'set': {'chitin.m_pEngineStore': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
