"""0x692A50 CScreenWorld::StartDeath, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 78 of the 84
basic blocks of the original.  The 7843 and 7901 UTIL_ASSERTs fire by
pinning the PURE lookups this+0x30.GetPanel(0x11) and its
GetControl(0x2) to NULL.
Unreached: 0x692B1F, 0x692CBA, 0x692DCE (and 0x692A92) are the dead
add-esp,0x10 tails behind noreturn UtilAssert 0x780C00.  The 7811
pGame-NULL assert (0x692A7D) is steerable only by a plant that NULLs
ours first (verdict NULL), so it stays unreached here.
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
    # UTIL_ASSERT 7901: pPanel(17)->GetControl(2) NULL.
    'assert-7901': {'seed': 18, 'set': {'this+0x30.GetPanel(0x11).GetControl(0x2)': 0}},  # 0x692DB9
    # NOTE: the 7811 pGame-NULL assert (0x692A7D) is NOT steerable here: the
    # chitin.m_pObjectGame: 0 plant NULLs ours before its assert fires
    # (verdict NULL), so the set stays out.
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
