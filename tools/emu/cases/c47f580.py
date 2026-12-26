"""0x47F580 CGameContainer::Render, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 44 of the 112
basic blocks of the original.
"""
import world

CASE = world.case(0x47F580, 2180, 'CGameContainer', 'CGameContainer::Render', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 368, 'set': {'this.m_containerType': 4, 'this.m_drawPoly': 7}},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 3, 'set': {'this.m_containerType': 4, 'this.m_drawPoly': 7}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 15},
    'draw-5': {'seed': 17},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
