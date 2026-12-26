"""0x4A6230 CGameEffectCharm::ApplyEffect, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 96 of the 103
basic blocks of the original.
"""
import world

CASE = world.case(0x4A6230, 1965, 'CGameEffectCharm', 'CGameEffectCharm::ApplyEffect', real=('CGameObject::GetAIType',), clean=True)

SETS = {
    'draw-1': {'seed': 4, 'set': {
        'this.m_dwFlags': 1,
        'this.m_numDice': 2,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 5,
    }},
    'draw-2': {'seed': 17, 'set': {
        'this.m_dwFlags': 2,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 0,
    }},
    'draw-3': {'seed': 21, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-4': {'seed': 10, 'set': {
        'this.m_dwFlags': 2,
        'this.m_numDice': 2,
        'this.m_sourceID': -1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 1,
        'GetClassLevel#0.ret': 5,
    }},
    'draw-5': {'seed': 1, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': -1,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 1,
        'GetClassLevel#0.ret': 0,
    }},
    'draw-6': {'seed': 22, 'set': {
        'this.m_dwFlags': 3,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-7': {'seed': 368, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': 255,
        'this.m_sourceID': 1,
        'GetClassLevel#0.ret': 0,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
    }},
    'draw-8': {'seed': 18, 'set': {
        'this.m_dwFlags': 0,
        'this.m_numDice': -1,
        'this.m_sourceID': 1,
        'this.m_durationType': 1,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
    'draw-9': {'seed': 24, 'set': {
        'this.m_dwFlags': 1,
        'this.m_numDice': -1,
        'this.m_sourceID': -1,
        'this.m_durationType': 4,
        'GetShare#0.ret': 0,
        'GetClassLevel#0.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
