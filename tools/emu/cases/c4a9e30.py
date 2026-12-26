"""0x4A9E30 CGameEffectDamage::CheckSave, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 77 of the 153
basic blocks of the original.
"""
import world

CASE = world.case(0x4A9E30, 2189, 'CGameEffectDamage', 'CGameEffectDamage::CheckSave', clean=True)

SETS = {
    'draw-1': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_savingThrow': 9,
        'this.m_dwFlags': 3,
    }},
    'draw-2': {'seed': 11, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_savingThrow': 9,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 1,
    }},
    'draw-3': {'seed': 286, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 3,
        'this.m_savingThrow': 9,
    }},
    'draw-4': {'seed': 268, 'set': {
        'this.m_savingThrow': 8,
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_dwFlags': 65539,
    }},
    'draw-5': {'seed': 6, 'set': {
        'arg0.m_derivedStats.m_nMirrorImages': 0,
        'arg0.m_derivedStats.m_nStoneSkins': 0,
        'this.m_savingThrow': 9,
        'this.m_dwFlags': 3,
        'CheckSave#0.ret': 0,
        'CGameSprite->GetAIType#0.ret.m_nRace': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
