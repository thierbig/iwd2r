"""0x714410 CGameSprite::InitQuickSpellData, in a made-up world (tools/emu/world.py).

16 sets, found by the search in that module; they reach 108 of the 189
basic blocks of the original. classes that cast; for the others the original asserts and ours leaves the count at 0
"""
import world

CASE = world.case(0x714410, 2446, 'CGameSprite', 'CGameSprite::InitQuickSpellData', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CInfGame::GetSpellcasterIndex', 'CGameSpriteSpellList::Find', 'CGameSpriteSpellList::Get', 'CGameSpriteGroupedSpellList::Find', 'CGameSpriteGroupedSpellList::Get'), clean=True)

SETS = {
    'draw-0': {'seed': 23, 'set': {'arg3': 3}},
    'draw-1': {'seed': 0, 'set': {'arg3': 7, 'arg1': 3}},
    'draw-2': {'seed': 3, 'set': {'arg3': 11}},
    'draw-3': {'seed': 5, 'set': {'arg3': 7, 'arg1': 1}},
    'draw-4': {'seed': 5, 'set': {'arg3': 10, 'arg1': 2}},
    'draw-5': {'seed': 2, 'set': {'arg3': 3}},
    'draw-6': {'seed': 5, 'set': {'arg3': 10, 'arg1': 3}},
    'draw-7': {'seed': 1, 'set': {'arg3': 3}},
    'draw-8': {'seed': 22, 'set': {'arg3': 7, 'arg1': 2}},
    'draw-9': {'seed': 23, 'set': {'arg3': 2, 'CanCast#0.ret': 0}},
    'draw-10': {'seed': 4, 'set': {'arg3': 4}},
    'draw-11': {'seed': 5, 'set': {'arg3': 7}},
    'draw-12': {'seed': 22, 'set': {'arg3': 7}},
    'draw-13': {'seed': 22, 'set': {'arg3': 7, 'arg1': 3}},
    'draw-14': {'seed': 23, 'set': {'arg3': 2}},
    'draw-15': {'seed': 21, 'set': {'arg3': 10}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
