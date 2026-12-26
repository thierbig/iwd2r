"""0x718CE0 CGameSprite::ReadySpell, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 41 of the 43
basic blocks of the original.
"""
import world

CASE = world.case(0x718CE0, 1173, 'CGameSprite', 'CGameSprite::ReadySpell', ours=('map', '?ReadySpell@CGameSprite@@QAEXFHE@Z'), clean=True)

SETS = {
    'draw-0': {'seed': 29, 'set': {'arg0': 8, 'arg1': 4}},
    'draw-1': {'seed': 2, 'set': {'arg0': 8, 'arg1': 6}},
    'draw-2': {'seed': 7, 'set': {'arg0': 1, 'arg1': 2}},
    'draw-3': {'seed': 3, 'set': {'arg0': 1, 'arg1': 3}},
    'draw-4': {'seed': 549, 'set': {'arg0': 8, 'arg1': 4}},
    'draw-5': {'seed': 0, 'set': {'arg0': 2, 'arg1': 2}},
    'draw-6': {'seed': 1, 'set': {'arg0': 8, 'arg1': 4}},
    # DIFF while ours widened field_1E with its sign
    'class-word-negative': {'seed': 7, 'set': {'arg0': 1, 'arg1': 2, 'arg2': 0, 'this.m_currentUseButton.m_abilityId.m_targetType': 5, 'this.m_currentUseButton.m_abilityId.field_1E': 65535}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
