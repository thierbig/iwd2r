"""0x6AF990 CGameAnimationTypeMonsterOld::GetSndWalk, in a made-up world (tools/emu/world.py).

13 sets, found by the search in that module; they reach 32 of the 47
basic blocks of the original.
"""
import world

CASE = world.case(0x6AF990, 466, 'CGameAnimationTypeMonsterOld', 'CGameAnimationTypeMonsterOld::GetSndWalk', clean=True)

SETS = {
    'draw-0': {'seed': 4, 'set': {'this.m_animationID': 32768, 'arg0': 15}},
    'draw-1': {'seed': 1, 'set': {'this.m_animationID': 31232, 'arg0': 1}},
    'draw-2': {'seed': 24, 'set': {'this.m_animationID': 29696, 'arg0': 15}},
    'draw-3': {'seed': 0, 'set': {'this.m_animationID': 32518, 'arg0': 11}},
    'draw-4': {'seed': 2, 'set': {'this.m_animationID': 32518, 'arg0': 3}},
    'draw-5': {'seed': 3, 'set': {'this.m_animationID': 31488, 'arg0': 1}},
    'draw-6': {'seed': 7, 'set': {'this.m_animationID': 29458, 'arg0': 1}},
    'draw-7': {'seed': 8, 'set': {'this.m_animationID': 32514, 'arg0': 4}},
    'draw-8': {'seed': 11, 'set': {'this.m_animationID': 29442, 'arg0': 7}},
    'draw-9': {'seed': 23, 'set': {'this.m_animationID': 30976, 'arg0': 2}},
    'draw-10': {'seed': 1, 'set': {'this.m_animationID': 29952, 'arg0': 2}},
    'draw-11': {'seed': 5, 'set': {'this.m_animationID': 32768, 'arg0': 15}},
    'draw-12': {'seed': 15, 'set': {'this.m_animationID': 32518, 'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
