"""0x61A980 CUIControlButtonCharGenSkillsPlusMinus::AdjustValue, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 32 of the 50
basic blocks of the original.
"""
import world

CASE = world.case(0x61A980, 664, 'CUIControlButtonCharGenSkillsPlusMinus', 'CUIControlButtonCharGenSkillsPlusMinus::AdjustValue')

SETS = {
    'draw-0': {'seed': 744, 'set': {'this.m_nID': 22}},
    'draw-1': {'seed': 268},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 744, 'set': {
        'this.m_nID': 22,
        'GetDeny#0.out2.m_startTypeAI.m_nEnemyAlly': 15927,
        'GetDeny#0.out2.m_startTypeAI.m_nClassMask': 65535,
        'GetDeny#0.out2.m_startTypeAI.m_nSpecific': 1,
    }},
    'draw-4': {'seed': 744, 'set': {'this.m_nID': 22, 'GetDeny#0.out2.m_startTypeAI.m_nAvClass': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
