"""0x711CB0 CGameObject85BFE8::~CGameObject85BFE8, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 16 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x711CB0, 212, 'CGameObject85BFE8', 'CGameObject85BFE8::~CGameObject85BFE8')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 0, 'set': {'this.m_pStates': 0, 'this.m_pParticles': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_pGrid': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
