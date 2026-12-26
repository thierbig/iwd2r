"""0x46BAD0 CGameArea::sub_46BAD0, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 139 of the 143
basic blocks of the original.
"""
import world

CASE = world.case(0x46BAD0, 2442, 'CGameArea', 'CGameArea::sub_46BAD0', real=('CGameObject::GetPos', 'CGameObject::GetObjectType'), range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'GetShare#4.out2.m_pos.0': 1161118110,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-1': {'seed': 33, 'set': {
        'GetShare#1.ret': 3435973634,
        'GetShare#3.out2.m_pos.4': 0,
        'IsVisibleToCaller#0.ret': 1,
        'OnList#0.ret': 0,
        'GetShare#3.out2.m_baseStats.field_294': 2,
        'arg8': 1,
        'GetShare#2.ret': 14124,
        'GetShare#3.out2.m_objectType': 49,
        'GetShare#3.out2.m_derivedStats.m_generalState': 268435710,
        'GetShare#3.out2.m_activeAI': 1,
        'OfType#0.ret': 1,
        'arg4': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-2': {'seed': 3, 'fix': {}},
    'draw-3': {'seed': 0, 'fix': {}},
    'draw-4': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-5': {'seed': 33, 'set': {
        'GetShare#1.ret': 3435973634,
        'GetShare#3.out2.m_pos.4': 0,
        'IsVisibleToCaller#0.ret': 1,
        'OnList#0.ret': 0,
        'GetShare#3.out2.m_baseStats.field_294': 2,
        'arg8': 1,
        'GetShare#2.ret': 14124,
        'GetShare#3.out2.m_objectType': 49,
        'GetShare#3.out2.m_derivedStats.m_generalState': 268435710,
        'GetShare#3.out2.m_activeAI': 1,
        'OfType#0.ret': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-6': {'seed': 33, 'set': {
        'GetShare#1.ret': 3435973634,
        'GetShare#3.out2.m_pos.4': 0,
        'IsVisibleToCaller#0.ret': 1,
        'OnList#0.ret': 0,
        'GetShare#3.out2.m_baseStats.field_294': 2,
        'arg8': 1,
        'GetShare#2.ret': 14124,
        'GetShare#3.out2.m_objectType': 49,
        'GetShare#3.out2.m_derivedStats.m_generalState': 268435710,
        'GetShare#3.out2.m_activeAI': 1,
        'OfType#0.ret': 1,
        'arg4': 0,
        'GetShare#0.out2.m_pos.0': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-7': {'seed': 6, 'fix': {}},
    'draw-8': {'seed': 33, 'set': {'GetCharacterPortraitNum#0.ret': 3435921407}, 'fix': {}},
    'draw-9': {'seed': 3, 'set': {'arg3': 0}, 'fix': {}},
    'draw-10': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_animation.m_animation': 0,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-11': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'arg8': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-12': {'seed': 33, 'set': {
        'GetShare#1.ret': 3435973634,
        'GetShare#3.out2.m_pos.4': 0,
        'IsVisibleToCaller#0.ret': 1,
        'GetShare#2.ret': 14124,
        'GetShare#3.out2.m_objectType': 49,
        'GetShare#3.out2.m_animation.m_animation': 0,
    }, 'fix': {}},
    'draw-13': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'arg2': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
    'draw-14': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'CGameSprite->GetAIType#0.ret.m_SpecialCase[4]': 1,
    }, 'fix': {'chitin.m_pObjectGame': 'CInfGame*', 'CGameSprite->GetVertListPos#0.ret.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x0.0x0.0x0': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x8': 'void*', 'CGameSprite->GetVertListPos#0.ret.0x4.0x4.0x4': 'void*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
