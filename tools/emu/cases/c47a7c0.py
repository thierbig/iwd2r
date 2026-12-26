"""0x47A7C0 CGameAreaNotes::~CGameAreaNotes, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 27 of the 28
basic blocks of the original.
"""
import world

CASE = world.case(0x47A7C0, 315, 'CGameAreaNotes', 'CGameAreaNotes::~CGameAreaNotes')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0, 'set': {'this.m_areaNoteGrid': 0}},
    'draw-2': {'seed': 0, 'set': {'this.m_pControlInfo': 0, 'this.m_areaNoteList.count': 2}},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 6},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
