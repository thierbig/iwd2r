"""0x693710 CScreenWorld::sub_693710, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 32 of the 32
basic blocks of the original.
panels-walk drives the last two.  Clusters 2..4 (0x693763/0x6937b3/0x6937ff)
re-test the two entry guards ([chitin+0x1032] != 0,
[[0x8cf6d8]+0x96e] != [0x85e65c]) before picking their panel id; only pure
GetPanel/GetControl stubs run between, so the arms 0x69378e/0x6937de/0x69382a
are provably dead and the walk set does not chase them.  What is live: every
cluster calls GetPanel(0x15/0x16/0x13) and only an ACTIVE panel
([eax+0xf4] m_bActive != 0) reaches its GetControl -- the walk set pins all
three panels active, pins the first three GetControl results (panel 0x15
GetControl(0x3), panel 0x16 GetControl(0x3), panel 0x13 GetControl(0x5)) to
NULL so no cluster jumps to the found-tail 0x69384b early, and lets panel
0x15 GetControl(0x5) in the last cluster keep its default non-NULL result:
that cluster then falls through 0x69383e (GetControl) and 0x693847 (its
result test) into the found-tail.
"""
import world

CASE = world.case(0x693710, 334, 'CScreenWorld', 'CScreenWorld::sub_693710')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 14},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 6, 'set': {
        'this+0x30.GetPanel(0x13).m_bActive': 1,
        'chitin.cNetwork.m_nServiceProvider': 1,
    }},
    'draw-5': {'seed': 16},
    'panels-walk': {'seed': 6, 'set': {
        'this+0x30.GetPanel(0x15).m_bActive': 1,
        'this+0x30.GetPanel(0x16).m_bActive': 1,
        'this+0x30.GetPanel(0x13).m_bActive': 1,
        'this+0x30.GetPanel(0x15).GetControl(0x3)': 0,
        'this+0x30.GetPanel(0x16).GetControl(0x3)': 0,
        'this+0x30.GetPanel(0x13).GetControl(0x5)': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
