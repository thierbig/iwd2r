"""0x72B870 CGameSprite::ResolveTargetPoint, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 16
basic blocks of the original.
"""
import world

CASE = world.case(0x72B870, 219, 'CGameSprite', 'CGameSprite::ResolveTargetPoint', real=('CAIAction::GetActionID',), clean=True)

SETS = {
    'draw-0': {'seed': 1, 'set': {'arg0.m_actionID': 84, 'arg1': 0}},
    'draw-1': {'seed': 3, 'set': {'arg0.m_actionID': 23, 'arg1': 0}},
    'draw-2': {'seed': 12, 'set': {'arg0.m_actionID': 27, 'arg1': 1}},
    'draw-3': {'seed': 0, 'set': {'arg0.m_actionID': 7, 'arg1': 0}},
    'draw-4': {'seed': 4, 'set': {'arg0.m_actionID': 83, 'arg1': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
