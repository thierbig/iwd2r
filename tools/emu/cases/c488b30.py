"""0x488B30 CGameDoor::Render, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 46 of the 151
basic blocks of the original.
"""
import world

CASE = world.case(0x488B30, 1916, 'CGameDoor', 'CGameDoor::Render', clean=True)

SETS = {
    'draw-0': {'seed': 15},
    'draw-1': {'seed': 3},
    'draw-2': {'seed': 6, 'set': {'this.m_id': 2, 'this.m_pArea.m_iPicked': 2}},
    'draw-3': {'seed': 6},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 17},
    'draw-6': {'seed': 23},
    'draw-7': {'seed': 24},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
