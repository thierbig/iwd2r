"""0x4B34F0 CGameEffectAnimationChange::~CGameEffectAnimationChange, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 37 of the 48
basic blocks of the original. The game is never being destroyed and field_18C is never -1 in these sets: ours leaves the sprite, or its animation, alone then (two DEVIATIONs in src/CGameEffect.cpp).
"""
import world

CASE = world.case(0x4B34F0, 835, 'CGameEffectAnimationChange', 'CGameEffectAnimationChange::~CGameEffectAnimationChange')

SETS = {
    'draw-0': {'seed': 2, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 0,
        'this.field_188': 1,
    }},
    'draw-1': {'seed': 0, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 58384,
        'this.field_188': 0,
    }},
    'draw-2': {'seed': 4, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 0,
        'this.field_188': 1,
    }},
    'draw-3': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 28928,
        'this.field_188': 1,
    }},
    # found by hand: a wearer without an area, a wearer nobody can share at first, one that is gone
    'no-area': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 0xE410,
        'this.field_188': 1,
        'GetShare#0.out2.m_pArea': 0,
    }},
    'shared': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 0xE410,
        'this.field_188': 1,
        'GetShare#0.ret': 4,
        'GetShare#1.ret': 5,
        'GetShare#2.ret': 0,
    }},
    'gone': {'seed': 5, 'set': {
        'chitin.m_pObjectGame.m_bInDestroyGame': 0,
        'this.field_18C': 0xE410,
        'this.field_188': 1,
        'GetShare#0.ret': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
