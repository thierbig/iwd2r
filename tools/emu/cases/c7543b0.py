"""0x7543B0 CGameSprite::StartDialog, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 69 of the 75
basic blocks of the original.
"""
import world

CASE = world.case(0x7543B0, 1214, 'CGameSprite', 'CGameSprite::StartDialog', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CAITrigger::CAITrigger', 'CAITrigger::operator='), clean=True, plain=('new#3', 'new#4'))

SETS = {
    'draw-0': {'seed': 31},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 15},
    'draw-3': {'seed': 37},
    'draw-4': {'seed': 38},
    'draw-5': {'seed': 4},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
