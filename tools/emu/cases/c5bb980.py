"""0x5BB980 CInfGame::UseMagicOnGround, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 70 of the 73
basic blocks of the original.
"""
import world

CASE = world.case(0x5BB980, 2182, 'CInfGame', 'CInfGame::UseMagicOnGround', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 532},
    'draw-1': {'seed': 28, 'set': {'GetDeny#1.out2.m_currentUseButton.m_abilityId.m_itemType': 2}},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 286},
    'draw-4': {'seed': 4},
    'draw-5': {'seed': 28},
    'draw-6': {'seed': 8},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
