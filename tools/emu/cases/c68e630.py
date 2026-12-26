"""0x68E630 CScreenWorld::UpdateContainerStatus, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 17
basic blocks of the original.
"""
import world

CASE = world.case(0x68E630, 174, 'CScreenWorld', 'CScreenWorld::UpdateContainerStatus')

SETS = {
    'draw-0': {'seed': 18},
    'draw-1': {'seed': 612},
    'draw-2': {'seed': 18, 'set': {'this+0x30.GetPanel(0x8).m_bActive': 1}},
    'draw-3': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
