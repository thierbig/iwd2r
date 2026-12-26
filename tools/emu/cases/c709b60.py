"""0x709B60 CGameSprite::UpdateSpriteEffect, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 81 of the 238
basic blocks of the original.
"""
import world

CASE = world.case(0x709B60, 3246, 'CGameSprite', 'CGameSprite::UpdateSpriteEffect', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 3},
    'draw-4': {'seed': 1},
    'draw-5': {'seed': 1, 'set': {'IsEndOfSequence#2.ret': 1}},
    'draw-6': {'seed': 1, 'set': {'rand#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
