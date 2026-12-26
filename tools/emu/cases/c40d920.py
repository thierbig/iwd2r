"""0x40D920 CAIObjectType::sub_40D920, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 2 of the 2
basic blocks of the original.
"""
import world

CASE = world.case(0x40D920, 18, 'CAIObjectType', 'CAIObjectType::sub_40D920', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'this.m_nLocationType': 1}},
    'draw-1': {'seed': 1, 'set': {'this.m_nLocationType': 2}},
    'draw-2': {'seed': 4, 'set': {'this.m_nLocationType': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
