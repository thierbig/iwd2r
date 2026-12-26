"""0x4C3AA0 CGameEffectDisguise::~CGameEffectDisguise, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 45 of the 52
basic blocks of the original.
"""
import world

CASE = world.case(0x4C3AA0, 888, 'CGameEffectDisguise', 'CGameEffectDisguise::~CGameEffectDisguise', real=('CGameObject::GetPos',))

SETS = {
    'draw-0': {'seed': 1, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 1,
        'GetShare#0.ret': 5,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 1,
        'GetShare#0.out2.m_pArea': 0,
    }},
    'draw-2': {'seed': 1, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 1,
    }},
    'draw-3': {'seed': 2, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': -1,
        'this.field_188': 1,
    }},
    'draw-4': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 1,
        'GetShare#0.out2.m_animation.m_animation': 0,
    }},
    'draw-5': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 1,
    }},
    'draw-6': {'seed': 9, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 24576,
        'this.field_188': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
