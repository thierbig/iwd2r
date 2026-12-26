"""0x708280 CGameSprite::StartSpriteEffect, in a made-up world (tools/emu/world.py).

20 sets, found by the search in that module; they reach 171 of the 192
basic blocks of the original.
"""
import world

CASE = world.case(0x708280, 2741, 'CGameSprite', 'CGameSprite::StartSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 17, 'set': {
        'arg0': 2,
        'arg1': 0,
        'arg3': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-1': {'seed': 33, 'set': {
        'arg0': 4,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 7,
        'this.m_spriteEffectBaseIntensity': 3,
    }, 'fix': {}},
    'draw-2': {'seed': 7, 'set': {
        'arg0': 3,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-3': {'seed': 0, 'set': {
        'arg0': 1,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-4': {'seed': 24, 'set': {
        'arg0': 0,
        'arg1': 6,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-5': {'seed': 31, 'set': {
        'arg0': 1,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-6': {'seed': 12, 'set': {
        'arg0': 3,
        'arg1': 2,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-7': {'seed': 16, 'set': {
        'arg0': 0,
        'arg1': 4,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-8': {'seed': 12, 'set': {
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-9': {'seed': 20, 'set': {
        'arg0': 0,
        'arg1': 5,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-10': {'seed': 24, 'set': {
        'arg0': 2,
        'arg1': 2,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-11': {'seed': 19, 'set': {
        'arg0': 2,
        'arg1': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-12': {'seed': 35, 'set': {
        'arg0': 4,
        'arg3': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'this.m_spriteEffectRandomIntensity': 3,
        'this.m_pSpriteEffectArray': 0,
        'GetResObject#0.ret': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 0, 'set': {
        'arg0': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-14': {'seed': 32, 'set': {
        'arg1': 1,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-15': {'seed': 28, 'set': {
        'arg0': 2,
        'arg1': 3,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-16': {'seed': 20, 'set': {
        'arg0': 5,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
    }, 'fix': {}},
    'draw-17': {'seed': 0, 'set': {
        'arg0': 0,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 2,
        'this.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-18': {'seed': 12, 'set': {
        'arg0': 0,
        'arg1': 3,
        'arg2': 0,
        'arg3': 0,
        'GetColorBlood#0.ret': 47,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 3,
        'GetNumberSequences#0.ret': 1,
        'this.m_spriteEffectBaseIntensity': 0,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectVidCell.cResRef': b'',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_spriteSplashVidCell.m_header.0x4': 'void*'}},
    'draw-19': {'seed': 16, 'set': {
        'arg0': 0,
        'arg1': 4,
        'arg2': 0,
        'arg3': 0,
        'GetColorBlood#0.ret': 47,
        'GetColorBlood#1.ret': 47,
        'CGameAnimationType->GetColorBlood#0.ret': 47,
        'CGameAnimationType->GetColorBlood#1.ret': 47,
        'GetSequenceLength#0.ret': 3,
        'GetNumberSequences#0.ret': 1,
        'this.m_spriteEffectBaseIntensity': 0,
        'this.m_spriteEffectRandomIntensity': 1,
        'this.m_spriteEffectVidCell.cResRef': b'',
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'this.m_spriteSplashVidCell.m_header.0x4': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
