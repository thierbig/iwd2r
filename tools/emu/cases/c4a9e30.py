"""0x4A9E30 CGameEffectDamage::CheckSave, in a made-up world (tools/emu/world.py).

14 sets, found by the search in that module; they reach 114 of the 153
basic blocks of the original.
"""
import world

CASE = world.case(0x4A9E30, 2189, 'CGameEffectDamage', 'CGameEffectDamage::CheckSave', clean=True)

SETS = {
    'draw-0': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
        'sub_724690#1.ret': 1,
        'FindKey#0.ret': 0,
    }},
    'draw-1': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'FindKey#0.ret': 0,
    }},
    'draw-2': {'seed': 268, 'set': {
        'this.m_savingThrow': 8,
        'arg0.m_derivedStats.m_nMirrorImages': 1,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 65539,
        '~CSound#0.ret': 0,
        'arg0.0x552a.0x0.0x0.0x0.0x0.0x0.0x0.0x8.0xc': 119,
        'arg0.0x54fe.0x0.0x0.0x0.0x8.0xc': 0,
    }},
    'draw-3': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
    }},
    'draw-4': {'seed': 268, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 65539,
    }},
    'draw-5': {'seed': 286, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
    }},
    'draw-6': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
        'sub_724690#1.ret': 1,
        'FindKey#0.ret': 0,
        'GetResObject#0.ret': 0,
    }},
    'draw-7': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
    }},
    'draw-8': {'seed': 6, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'CGameSprite->GetAIType#0.ret.m_nRace': 4294967230,
    }},
    'draw-9': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }},
    'draw-10': {'seed': 286, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 254,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 1,
        'sub_585DA0#0.ret': 1,
        'arg0.0x552a.0x0': 0,
        'arg0.0x552a.0x8.0xc': None,
        'arg0.0x54fe.0x0.0x0.0x0.0x0.0x0.0x8.0xc': 119,
    }},
    'draw-11': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
        'sub_724690#1.ret': 1,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }},
    'draw-12': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_savingThrow': 9,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
        'sub_724690#1.ret': 1,
    }},
    'draw-13': {'seed': 268, 'set': {
        'this.m_savingThrow': 8,
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 65539,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
