"""0x738E70 CGameSprite::AttackReevaluate, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 127 of the 208
basic blocks of the original.
"""
import world

CASE = world.case(0x738E70, 3309, 'CGameSprite', 'CGameSprite::AttackReevaluate', clean=True)

SETS = {
    'draw-0': {'seed': 35},
    'draw-1': {'seed': 10, 'set': {'GetTargetShareAIType#0.ret.m_derivedStats.m_generalState': 18817}},
    'draw-2': {'seed': 2, 'set': {'PlaySong#0.ret': 1, 'GetAbility#0.ret.0x0': 2}},
    'draw-3': {'seed': 18},
    'draw-4': {'seed': 2, 'set': {'CheckLOS#0.ret': 1, 'this.m_equipment.m_items[1]': 0}},
    'draw-5': {'seed': 19},
    'draw-6': {'seed': 3},
    'draw-7': {'seed': 10},
    'draw-8': {'seed': 23},
    'draw-9': {'seed': 1, 'set': {'GetTargetShareAIType#0.ret.m_animation.m_animation': 0}},
    'draw-10': {'seed': 2},
    'draw-11': {'seed': 32},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
