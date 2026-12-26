"""0x5C2630 CInfGame::FeedBack, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 85 of the 140
basic blocks of the original.
"""
import world

CASE = world.case(0x5C2630, 2486, 'CInfGame', 'CInfGame::FeedBack', self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65535, 'arg0': 2}},
    'draw-1': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534}},
    'draw-2': {'seed': 0, 'set': {'arg0': 5, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 16}},
    'draw-3': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534, 'arg0': 7}},
    'draw-4': {'seed': 21},
    'draw-5': {'seed': 6, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-6': {'seed': 5, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-7': {'seed': 21, 'set': {'arg0': 3}},
    'draw-8': {'seed': 26, 'set': {'arg2': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65535}},
    'draw-9': {'seed': 1, 'set': {'arg2': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65535}},
    'draw-10': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534, 'arg0': 10}},
    'draw-11': {'seed': 5, 'set': {'arg0': 1, 'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 65534}},
    'draw-12': {'seed': 8, 'set': {'chitin.m_pObjectGame.m_cOptions.m_nEffectTextLevel': 17}},
    'draw-13': {'seed': 32},
    'draw-14': {'seed': 35},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
