"""0x692090 CScreenWorld::HandleDeathReaction, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 33 of the 36
basic blocks of the original.
"""
import world

CASE = world.case(0x692090, 498, 'CScreenWorld', 'CScreenWorld::HandleDeathReaction')

SETS = {
    'draw-0': {'seed': 0, 'fix': {}},
    'draw-1': {'seed': 2, 'fix': {}},
    'draw-2': {'seed': 1, 'fix': {}},
    'draw-3': {'seed': 2, 'set': {'this.m_deathSoundList.n0.data.m_pTrigger': 0}, 'fix': {}},
    'draw-4': {'seed': 0, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 3, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
