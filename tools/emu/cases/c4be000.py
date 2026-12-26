"""0x4BE000 CGameEffectAddInnateAbility::ApplyEffect, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 21 of the 24
basic blocks of the original.
"""
import world

CASE = world.case(0x4BE000, 417, 'CGameEffectAddInnateAbility', 'CGameEffectAddInnateAbility::ApplyEffect', clean=True)

SETS = {
    'draw-0': {'seed': 9, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 0,
        'this.m_res': b'SPIN122\x00',
    }},
    'draw-1': {'seed': 1, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 1,
        'this.m_res': b'SPIN123\x00',
    }},
    'draw-2': {'seed': 2, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 0,
        'this.m_res': b'SPIN122\x00',
    }},
    'draw-3': {'seed': 3, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 1,
        'this.m_res': b'SPIN122\x00',
    }},
    'draw-4': {'seed': 0, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 0,
        'this.m_res': b'SPIN122\x00',
        'AddSpecialAbility#0.ret': 2,
    }},
    'draw-5': {'seed': 0, 'set': {
        'FindKey#0.ret': 1,
        'Find#0.ret': 1,
        'Find#1.ret': 0,
        'this.m_res': b'SPIN122\x00',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
