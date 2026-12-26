"""0x4A9E30 CGameEffectDamage::CheckSave, in a made-up world (tools/emu/world.py).

18 sets, found by the search in that module; they reach 142 of the 153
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
    }, 'fix': {}},
    'draw-1': {'seed': 7, 'set': {
        'arg0.0x552a.0x8.0xc': 218,
        'arg0.0x54fe.0x0': 0,
        'arg0.0x54fe.0x8.0xc': 426,
    }, 'fix': {}},
    'draw-2': {'seed': 13, 'set': {
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 13, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 2,
        'arg0.0x552a': 0,
        'arg0.0x54fe.0x8.0xc': 119,
    }, 'fix': {}},
    'draw-4': {'seed': 22, 'set': {'arg0.m_derivedStats.m_nStoneSkins': 0, 'this.m_dwFlags': 3}, 'fix': {}},
    'draw-5': {'seed': 21, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
    }, 'fix': {}},
    'draw-6': {'seed': 15, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 2,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'arg0.0x552a': 'void*', 'arg0.0x552a.0x8': 'void*', 'arg0.0x54fe': 'void*', 'arg0.0x54fe.0x8': 'void*', 'arg0.0x54fe.0x0': 'void*', 'arg0.0x54fe.0x0.0x0': 'void*', 'arg0.m_derivedStats.m_nStoneSkins': 'void*', 'arg0.0x552a.0x8.0xc': 'void*', 'arg0.0x54fe.0x0.0x8': 'void*', 'arg0.0x54fe.0x0.0x0.0x8': 'void*', 'arg0.0x54fe.0x0.0x0.0x8.0xc': 'void*', 'arg0.0x54fe.0x0.0x0.0x0': 'void*', 'arg0.0x54fe.0x8.0xc': 'void*'}},
    'draw-7': {'seed': 5, 'set': {'arg0.m_derivedStats.m_nMirrorImages': 0, 'this.m_dwFlags': 3}, 'fix': {}},
    'draw-8': {'seed': 26, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 1,
        'arg0.0x54fe.0x0': 0,
        'arg0.0x54fe.0x8.0xc': 218,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'arg0.0x552a': 'void*', 'arg0.0x552a.0x8': 'void*', 'arg0.0x54fe': 'void*', 'arg0.0x54fe.0x8': 'void*', 'arg0.0x54fe.0x0': 'void*', 'arg0.0x54fe.0x0.0x0': 'void*', 'arg0.m_derivedStats.m_nStoneSkins': 'void*', 'arg0.0x552a.0x8.0xc': 'void*', 'arg0.0x54fe.0x0.0x8': 'void*', 'arg0.0x54fe.0x0.0x0.0x8': 'void*', 'arg0.0x54fe.0x0.0x0.0x8.0xc': 'void*', 'arg0.0x54fe.0x0.0x0.0x0': 'void*', 'arg0.0x54fe.0x8.0xc': 'void*'}},
    'draw-9': {'seed': 10, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 2,
        'arg0.0x552a.0x8.0xc': 426,
        'arg0.0x54fe': 0,
    }, 'fix': {}},
    'draw-10': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-11': {'seed': 0, 'set': {'CGameSprite->GetAIType#0.ret.m_nRace': 190}, 'fix': {}},
    'draw-12': {'seed': 6, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
    }, 'fix': {}},
    'draw-13': {'seed': 25, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 2,
        'arg0.0x552a.0x8.0xc': 119,
    }, 'fix': {}},
    'draw-14': {'seed': 18, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 8,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }, 'fix': {}},
    'draw-15': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
        'FindKey#1.ret': 0,
    }, 'fix': {}},
    'draw-16': {'seed': 19, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-17': {'seed': 13, 'set': {
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
        'FindKey#0.ret': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
