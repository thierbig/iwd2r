"""0x46BAD0 CGameArea::sub_46BAD0, in a made-up world (tools/emu/world.py).

15 sets, found by the search in that module; they reach 139 of the 143
basic blocks of the original.
"""
import world

CASE = world.case(0x46BAD0, 2442, 'CGameArea', 'CGameArea::sub_46BAD0', real=('CGameObject::GetPos', 'CGameObject::GetPos', 'CGameObject::GetObjectType'), range={'\\.nArea[XY]$': (0, 5, 320, 640, 1200, 5120), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
    }},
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
    }},
    'draw-2': {'seed': 3},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'GetShare#4.out2.m_pos.0': 1161118110,
    }},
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
    }},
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
    }},
    'draw-7': {'seed': 6},
    'draw-8': {'seed': 33, 'set': {'GetCharacterPortraitNum#0.ret': 3435921407}},
    'draw-9': {'seed': 3, 'set': {'arg3': 0}},
    'draw-10': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_baseStats.field_294': 2,
        'arg8': 1,
    }},
    'draw-11': {'seed': 20, 'set': {
        'GetShare#0.out2.m_pos.4': 14124,
        'GetShare#4.out2.m_pos.4': 3940323074,
        'GetShare#4.out2.m_objectType': 49,
        'GetShare#4.out2.m_animation.m_animation': 0,
    }},
    'draw-12': {'seed': 33, 'set': {
        'GetShare#1.ret': 3435973634,
        'GetShare#3.out2.m_pos.4': 0,
        'IsVisibleToCaller#0.ret': 1,
        'GetShare#2.ret': 14124,
        'GetShare#3.out2.m_objectType': 49,
        'GetShare#3.out2.m_animation.m_animation': 0,
    }},
    'draw-13': {'seed': 33, 'set': {
        'CGameSprite->GetVertListPos#0.ret.0x0': 0,
        'GetShare#0.out2.m_pos.4': 1,
        'CGameSprite->GetObjectType#0.ret': 3435973681,
        'GetShare#1.out2.m_derivedStats.m_generalState': 4294965246,
        'IsVisibleToCaller#0.ret': 1,
        'OnList#0.ret': 0,
    }},
    'draw-14': {'seed': 33, 'set': {
        'GetShare#0.out2.m_pos.4': 1,
        'CGameSprite->GetObjectType#0.ret': 3435973681,
        'GetShare#1.out2.m_derivedStats.m_generalState': 4294965246,
        'IsVisibleToCaller#0.ret': 1,
        'GetShare#1.out2.m_animation.m_animation': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
