"""0x47D850 CGameContainer::CompressTime, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 24 of the 117
basic blocks of the original.
"""
import world

CASE = world.case(0x47D850, 1848, 'CGameContainer', 'CGameContainer::CompressTime', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 19, 'set': {'this.m_containerType': 4}},
    'draw-1': {'seed': 2},
    'draw-2': {'seed': 40},
    'draw-3': {'seed': 563, 'set': {'this.m_containerType': 4}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 1},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
