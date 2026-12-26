"""0x641800 CScreenMap::UpdateMainPanel, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 25
basic blocks of the original.
No set reaches the assertions at 0x641816, 0x64183D. No set reaches 0x6418DC,
0x6418FE, 0x641906, 0x641911, 0x64192A (CGameObjectArray::ReleaseShare),
0x641941.
"""
import world

CASE = world.case(0x641800, 368, 'CScreenMap', 'CScreenMap::UpdateMainPanel')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
