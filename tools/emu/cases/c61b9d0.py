"""0x61B9D0 CUIControlButtonCharGenGenderSelection::OnLButtonClick, in a made-up world (tools/emu/world.py).

7 sets, found by the search in that module; they reach 33 of the 38
basic blocks of the original.
No set reaches the assertion at 0x61BB73. No set reaches 0x61BA96
(CGameObjectArray::GetDeny), 0x61BB8C.
"""
import world

CASE = world.case(0x61B9D0, 555, 'CUIControlButtonCharGenGenderSelection', 'CUIControlButtonCharGenGenderSelection::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 12},
    'draw-1': {'seed': 11},
    'draw-2': {'seed': 11, 'set': {'this.m_nID': 7}},
    'draw-3': {'seed': 23},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 12, 'set': {'GetDeny#0.out2.m_startTypeAI.m_nLocationType': 3}},
    'draw-6': {'seed': 12, 'set': {
        'GetDeny#0.out2.m_startTypeAI.m_nClass': 15925,
        'OnLButtonClick#0.ret': 4294967295,
        'GetDeny#0.out2.m_startTypeAI.m_nEnemyAlly': 2,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
