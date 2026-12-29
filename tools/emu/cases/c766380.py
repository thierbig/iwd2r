"""0x766380 CGameSprite::MoveOntoArea, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 26 of the 27
basic blocks of the original (the miss is the dead tail behind the
noreturn UtilAssert at 0x7663e6).
"""
import world

CASE = world.case(0x766380, 541, 'CGameSprite', 'CGameSprite::MoveOntoArea', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 9},
    'draw-1': {'seed': 32},
    'draw-2': {'seed': 1, 'set': {'this.m_animation.m_animation': 0}},
    'draw-3': {'seed': 1},
    'draw-4': {'seed': 2},
    'new-null': {'seed': 9, 'set': {'new#0.ret': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
