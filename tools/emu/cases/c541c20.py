"""0x541C20 CRuleTables::GetAlignmentString, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 21 of the 23
basic blocks of the original.
"""
import world

CASE = world.case(0x541C20, 301, 'CRuleTables', 'CRuleTables::GetAlignmentString', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0': 34}},
    'draw-1': {'seed': 1, 'set': {'arg0': 35}},
    'draw-2': {'seed': 3, 'set': {'arg0': 49}},
    'draw-3': {'seed': 4, 'set': {'arg0': 33}},
    'draw-4': {'seed': 5, 'set': {'arg0': 18}},
    'draw-5': {'seed': 8, 'set': {'arg0': 50}},
    'draw-6': {'seed': 10, 'set': {'arg0': 17}},
    'draw-7': {'seed': 25, 'set': {'arg0': 19}},
    'draw-8': {'seed': 30, 'set': {'arg0': 51}},
    'draw-9': {'seed': 6, 'set': {'arg0': 0}},
    'draw-10': {'seed': 2, 'set': {'arg0': 35}},
    'draw-11': {'seed': 7, 'set': {'arg0': 18}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
