"""0x40CD80 CAIObjectType::sub_40CD80, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
"""
import world

CASE = world.case(0x40CD80, 326, 'CAIObjectType', 'CAIObjectType::sub_40CD80', clean=True)

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 1, 'set': {'this.m_nLocationType': 2}},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 8, 'set': {'arg0.m_pArea.m_cInfinity.nAreaY': 7}},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 3},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
