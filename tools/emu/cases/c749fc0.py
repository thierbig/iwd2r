"""0x749FC0 CGameSprite::ProtectObject, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 89 of the 142
basic blocks of the original.
"""
import world

CASE = world.case(0x749FC0, 2039, 'CGameSprite', 'CGameSprite::ProtectObject', clean=True)

SETS = {
    'draw-0': {'seed': 8},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 10},
    'draw-3': {'seed': 11},
    'draw-4': {'seed': 27},
    'draw-5': {'seed': 4, 'set': {'GetAbility#0.ret': 0}},
    'draw-6': {'seed': 2, 'set': {'sub_40CB20#0.ret.m_animation.m_animation': 0}},
    'draw-7': {'seed': 27, 'set': {'this.m_animation.m_animation': 0}},
    'draw-8': {'seed': 9},
    'draw-9': {'seed': 0},
    'draw-10': {'seed': 11, 'set': {'this.m_equipment.m_items[0]': 0}},
    'draw-11': {'seed': 8, 'set': {'GetAbility#0.ret': 0}},
    'draw-12': {'seed': 4, 'set': {'sub_40CB20#0.ret.m_animation.m_animation': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
