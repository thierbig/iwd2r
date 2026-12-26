"""0x708280 CGameSprite::StartSpriteEffect, in a made-up world (tools/emu/world.py).

11 sets, found by the search in that module; they reach 93 of the 192
basic blocks of the original.
"""
import world

CASE = world.case(0x708280, 2741, 'CGameSprite', 'CGameSprite::StartSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 20, 'set': {'arg1': 2}},
    'draw-1': {'seed': 20, 'set': {'arg0': 4}},
    'draw-2': {'seed': 31},
    'draw-3': {'seed': 25},
    'draw-4': {'seed': 2},
    'draw-5': {'seed': 3},
    'draw-6': {'seed': 0, 'set': {'this.m_pSpriteEffectArray': 0}},
    'draw-7': {'seed': 2, 'set': {'this.m_animation.m_animation': 0}},
    'draw-8': {'seed': 20, 'set': {'arg1': 1}},
    'draw-9': {'seed': 31, 'set': {'this.m_pSpriteEffectArrayPosition': None, 'arg0': 0}},
    'draw-10': {'seed': 31, 'set': {
        'this.m_spriteEffectBaseIntensity': 3,
        'SetPalette#0.ret': 10,
        'this.m_spriteEffectRandomIntensity': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
