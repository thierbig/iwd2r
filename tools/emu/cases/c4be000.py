"""0x4BE000 CGameEffectAddInnateAbility::ApplyEffect, in a made-up world (tools/emu/world.py).

7 sets: draw-0..5 found by the search in that module, draw-6 pins
FindKey#0.ret 0 to drive the early-return arm (exe 0x4be026: m_done
at this+0x110 = 1, return TRUE, no AddSpecialAbility) -- every searched
set answered FindKey 1, so the arm was never run.  They reach 22 of
the 24 basic blocks; the two misses (0x4be0dd, 0x4be10c) are the
`add esp` continuations behind the noreturn UtilAssert 0x780c00
vector-bounds checks (exe lines 2437/2438).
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
    'draw-6': {'seed': 7, 'set': {
        'FindKey#0.ret': 0,
        'this.m_res': b'SPIN122\x00',
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
