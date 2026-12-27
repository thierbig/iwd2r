"""0x692A50 CScreenWorld::StartDeath, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 78 of the 84
basic blocks of the original.  The 7843 UTIL_ASSERT fires by pinning
the PURE lookup this+0x30.GetPanel(0x11) to NULL.
Unreached: 0x692B1F, 0x692CBA, 0x692DCE (and 0x692A92) are the dead
add-esp,0x10 tails behind noreturn UtilAssert 0x780C00.  The 7811
pGame-NULL assert (0x692A7D) is steerable only by a plant that NULLs
ours first (verdict NULL).  The 7901 GetControl(2)-NULL assert head
0x692DB9 is not reachable by pinning either: the nested pin drives
ORIG into an instruction-budget ERROR.
"""
import world

CASE = world.case(0x692A50, 1030, 'CScreenWorld', 'CScreenWorld::StartDeath')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1, 'set': {'this.field_EA4': 19}},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 15},
    'draw-4': {'seed': 483},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 106},
    'draw-7': {'seed': 15, 'set': {
        'SetInactiveRender#0.ret': 18,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
    }},
    'draw-8': {'seed': 18},
    # UTIL_ASSERT 7843: GetPanel(17) NULL.
    'assert-7843': {'seed': 0, 'set': {'this+0x30.GetPanel(0x11)': 0}},  # 0x692CA5
    # NOTE: the 7811 pGame-NULL assert (head 0x692A7D) is NOT steerable here: the
    # chitin.m_pObjectGame: 0 plant NULLs ours before its assert fires (verdict
    # NULL; GetObjectGame ret pin is a no-op, getter inlined both sides).
    # NOTE: the 7901 GetControl(2)-NULL assert (head 0x692DB9) is NOT steerable
    # either: pin 'this+0x30.GetPanel(0x11).GetControl(0x2)': 0 drives ORIG into
    # an instruction-budget ERROR (icount 162, 28 calls) on seeds 0 and 18 both.
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
