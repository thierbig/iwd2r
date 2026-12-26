"""0x4A9E30 CGameEffectDamage::CheckSave, in a made-up world (tools/emu/world.py).

19 sets, found by the search in that module; they reach 142 of the 153
basic blocks of the original.
"""
import world

CASE = world.case(0x4A9E30, 2189, 'CGameEffectDamage', 'CGameEffectDamage::CheckSave', clean=True)

SETS = {
    'draw-0': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
    }},
    'draw-1': {'seed': 13, 'set': {
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
    }},
    'draw-2': {'seed': 7, 'set': {
        'arg0.0x552a.0x8.0xc': 218,
        'arg0.0x54fe.0x0': 0,
        'arg0.0x54fe.0x8.0xc': 426,
    }},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 22, 'set': {'arg0.m_derivedStats.m_nStoneSkins': 0, 'this.m_dwFlags': 3}},
    'draw-5': {'seed': 21, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
    }},
    'draw-6': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.0x552a.0x8.0xc': 426,
        'arg0.0x54fe.0x8.0xc': 218,
    }},
    'draw-7': {'seed': 15, 'set': {'arg0.m_derivedStats.m_nMirrorImages': 2}},
    'draw-8': {'seed': 25, 'set': {
        'arg0.m_derivedStats.m_nStoneSkins': 1,
        'arg0.0x552a': 0,
        'arg0.0x54fe': 0,
    }},
    'draw-9': {'seed': 5, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
    }},
    'draw-10': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
        'GetResObject#0.ret': 0,
    }},
    'draw-11': {'seed': 13, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 2,
        'arg0.0x552a': 0,
        'arg0.0x54fe.0x8.0xc': 119,
    }},
    'draw-12': {'seed': 25, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 2,
        'arg0.0x552a.0x0': 0,
        'arg0.0x552a.0x8.0xc': 119,
    }},
    'draw-13': {'seed': 0, 'set': {'CGameSprite->GetAIType#0.ret.m_nRace': 190}},
    'draw-14': {'seed': 6, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
    }},
    'draw-15': {'seed': 18, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }},
    'draw-16': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }},
    'draw-17': {'seed': 25, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 1,
        'arg0.0x552a': 0,
        'arg0.0x54fe': 0,
    }},
    'draw-18': {'seed': 26, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 1,
        'arg0.0x552a': 0,
        'arg0.0x54fe.0x0': 0,
        'arg0.0x54fe.0x8.0xc': 218,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
