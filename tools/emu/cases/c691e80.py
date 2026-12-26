"""0x691E80 CScreenWorld::StartDeathReaction, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 33 of the 35
basic blocks of the original.
No set reaches 0x691EED, 0x691FE8.
"""
import world

CASE = world.case(0x691E80, 528, 'CScreenWorld', 'CScreenWorld::StartDeathReaction')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'GetShare#0.ret': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetNumCharacters#0.ret': 1,
        'GetNumCharacters#1.ret': 1,
        'Orderable#0.ret': 1,
        'this.m_deathSoundList.count': 1,
    }},
    'draw-1': {'seed': 1, 'set': {
        'GetShare#0.ret': 0,
        'chitin.m_pObjectGame.m_nCharacters': 0,
        'GetNumCharacters#0.ret': 1,
        'GetNumCharacters#1.ret': 1,
        'Orderable#0.ret': 1,
        'this.m_deathSoundList.count': 0,
    }},
    'draw-2': {'seed': 2, 'set': {
        'GetShare#0.ret': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetNumCharacters#0.ret': 0,
        'GetNumCharacters#1.ret': 3,
        'Orderable#0.ret': 1,
        'this.m_deathSoundList.count': 0,
    }},
    'draw-3': {'seed': 3, 'set': {
        'GetShare#0.ret': 0,
        'chitin.m_pObjectGame.m_nCharacters': 1,
        'GetNumCharacters#0.ret': 1,
        'GetNumCharacters#1.ret': 3,
        'Orderable#0.ret': 1,
        'this.m_deathSoundList.count': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
