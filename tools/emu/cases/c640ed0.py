"""0x640ED0 CScreenMap::OnPortraitLClick, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 35 of the 41
basic blocks of the original.
No set reaches the assertion at 0x640F16. No set reaches 0x640FA1, 0x641011,
0x641021 (CGameObjectArray::ReleaseShare), 0x641043.

Without the fix (0x640FA1, a failed GetShare is given back) the set draw-1
differs.
"""
import world

CASE = world.case(0x640ED0, 606, 'CScreenMap', 'CScreenMap::OnPortraitLClick')

SETS = {
    'draw-0': {'seed': 5},
    'draw-1': {'seed': 6},
    'draw-2': {'seed': 18},
    'draw-3': {'seed': 5, 'set': {'GetShare#0.ret': 14124}},
    'draw-4': {'seed': 11},
    'draw-5': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
