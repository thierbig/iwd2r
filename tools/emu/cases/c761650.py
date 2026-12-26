"""0x761650 CGameSprite::sub_761650, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 43 of the 51
basic blocks of the original.
"""
import world

CASE = world.case(0x761650, 646, 'CGameSprite', 'CGameSprite::sub_761650', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'FindItemPersonal#0.ret': -1,
        'FindItemPersonal#1.ret': 10,
        'FindItemPersonal#2.ret': 40,
        'FindItemPersonal#3.ret': 10,
        'FindItemPersonal#4.ret': 40,
        'FindItemPersonal#5.ret': -1,
    }},
    'draw-1': {'seed': 1, 'set': {
        'FindItemPersonal#0.ret': 3,
        'FindItemPersonal#1.ret': -1,
        'FindItemPersonal#2.ret': 10,
        'FindItemPersonal#3.ret': 40,
        'FindItemPersonal#4.ret': 0,
        'FindItemPersonal#5.ret': 40,
    }},
    'draw-2': {'seed': 2, 'set': {
        'FindItemPersonal#0.ret': 3,
        'FindItemPersonal#1.ret': 3,
        'FindItemPersonal#2.ret': 3,
        'FindItemPersonal#3.ret': 0,
        'FindItemPersonal#4.ret': 3,
        'FindItemPersonal#5.ret': 3,
    }},
    'draw-3': {'seed': 4, 'set': {
        'FindItemPersonal#0.ret': 0,
        'FindItemPersonal#1.ret': 10,
        'FindItemPersonal#2.ret': 40,
        'FindItemPersonal#3.ret': 3,
        'FindItemPersonal#4.ret': -1,
        'FindItemPersonal#5.ret': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
