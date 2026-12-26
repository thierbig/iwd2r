"""0x709B60 CGameSprite::UpdateSpriteEffect, in a made-up world (tools/emu/world.py).

24 sets, found by the search in that module; they reach 214 of the 238
basic blocks of the original.
"""
import world

CASE = world.case(0x709B60, 3246, 'CGameSprite', 'CGameSprite::UpdateSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType', 'CVidCell::GetCurrentSequenceId'), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6), 'm_nCurrentSequence$': (0, 1, 2, 3)})

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 458752,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-1': {'seed': 2, 'set': {
        'this.m_spriteEffectSequenceLength': 1,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {}},
    'draw-2': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 4128768,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-4': {'seed': 5, 'set': {
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectSequenceLength': 2,
        'this.m_spriteEffectRandomIntensity': 2,
    }, 'fix': {}},
    'draw-5': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 65536,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 0, 'set': {
        'IsEndOfSequence#2.ret': 1,
        'this.m_spriteEffectDuration': 1,
        'this.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-7': {'seed': 4, 'set': {
        'this.m_derivedStats.m_visualEffects': 0,
        'this.m_spriteEffectDuration': 1,
        'this.m_spriteEffectRandomIntensity': 0,
    }, 'fix': {}},
    'draw-8': {'seed': 3, 'set': {'this.m_spriteEffectDuration': 0}, 'fix': {}},
    'draw-9': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-10': {'seed': 4, 'set': {
        'this.m_derivedStats.m_visualEffects': 67108864,
        'IsEndOfSequence#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-11': {'seed': 9, 'set': {
        'this.m_derivedStats.m_visualEffects': 268435456,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 0,
        'IsEndOfSequence#0.ret': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-14': {'seed': 8, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 4128768,
        'IsSoundPlaying#0.ret': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-15': {'seed': 2, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 458752,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-16': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 65536,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-17': {'seed': 1, 'set': {'this.m_pSpriteEffectArray': 0}, 'fix': {}},
    'draw-18': {'seed': 3, 'set': {
        'this.m_derivedStats.m_visualEffects': 2,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-19': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 67108864,
        'IsEndOfSequence#0.ret': 1,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-20': {'seed': 10, 'set': {
        'this.m_derivedStats.m_visualEffects': 4194304,
        'this.m_derivedStats.m_spellStates.0x4': 8323072,
        'IsSoundPlaying#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-21': {'seed': 5, 'set': {
        'this.m_derivedStats.m_visualEffects': 256,
        'IsEndOfSequence#0.ret': 1,
        'GetNumberSequences#0.ret': 0,
        'this.m_spriteEffectDuration': 0,
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {}},
    'draw-22': {'seed': 1, 'set': {
        'this.m_pSpriteEffectArray': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-23': {'seed': 2, 'set': {
        'this.m_spriteEffectSequenceLength': 1,
        'this.m_spriteEffectBaseIntensity': 1,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_spriteEffectSequenceNumber': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
