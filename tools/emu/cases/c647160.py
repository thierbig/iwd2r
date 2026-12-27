"""0x647160 CScreenMovies::EngineActivated, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 26 of the 30
basic blocks of the original.  The four UTIL_ASSERTs fire by pinning
the PURE lookups this+0x30.GetPanel(0x0/0x1/0x2) and its GetControl(0x2)
to NULL.
Unreached: 0x6471D1, 0x6471ED, 0x647226 and 0x64725C are the second
halves of the UTIL_ASSERT call sequences — execution passes through but
no basic block starts there (mid-TB fall-through never fires
UC_HOOK_BLOCK).
"""
import world

CASE = world.case(0x647160, 353, 'CScreenMovies', 'CScreenMovies::EngineActivated')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-1': {'seed': 0, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-2': {'seed': 4, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    'draw-3': {'seed': 6, 'set': {
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},
    # GetPanel = PURE: NULL rets fire the UTIL_ASSERTs.
    'assert-236': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x0)': 0,
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},  # 0x6471BC
    'assert-237': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x1)': 0,
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},  # 0x6471D8
    'assert-634': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x2)': 0,
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},  # 0x647211
    'assert-640': {'seed': 2, 'set': {
        'this+0x30.GetPanel(0x2).GetControl(0x2)': 0,
        'GetResObject#0.ret:type': 'CResCell*',
        'GetResObject#1.ret:type': 'CResCell*',
        'GetResObject#2.ret:type': 'CResCell*',
    }},  # 0x647247
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
