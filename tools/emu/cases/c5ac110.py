"""0x5AC110 CInfGame::CanSaveGame, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 39 of the 45
basic blocks of the original.
"""
import world

CASE = world.case(0x5AC110, 551, 'CInfGame', 'CInfGame::CanSaveGame', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 30},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 7},
    'draw-5': {'seed': 9},
    'draw-6': {'seed': 13},
    'draw-7': {'seed': 2, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bHostPermittedDialog': 0}},
    'draw-8': {'seed': 4, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bHostPermittedDialog': 0}},
    'draw-9': {'seed': 1},
    'draw-10': {'seed': 21},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
