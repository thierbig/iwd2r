"""0x5AF870 CInfGame::OnPortraitLClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 54 of the 54
basic blocks of the original.
"""
import world

CASE = world.case(0x5AF870, 1074, 'CInfGame', 'CInfGame::OnPortraitLClick', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'GetShare#0.out2.m_pArea': 0}},
    'draw-1': {'seed': 15},
    'draw-2': {'seed': 31, 'set': {'GetShare#0.ret': 0}},
    'draw-3': {'seed': 24},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 36},
    'draw-6': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
