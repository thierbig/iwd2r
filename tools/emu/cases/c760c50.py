"""0x760C50 CGameSprite::RunAwayFromNoLeaveArea, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 41 of the 162
basic blocks of the original.
"""
import world

CASE = world.case(0x760C50, 2076, 'CGameSprite', 'CGameSprite::RunAwayFromNoLeaveArea', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True)

SETS = {
    'draw-0': {'seed': 961, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0, 'GetAbility#0.ret.0x0': 2}},
    'draw-1': {'seed': 45, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0}},
    'draw-2': {'seed': 645, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0, 'this.m_pPath': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 645, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0, 'this.m_equipment.m_items[1]': 0}},
    'draw-5': {'seed': 366, 'set': {'this.m_pArea': 0, 'arg0.m_pArea': 0, 'GetAbility#0.ret.0x0': 2}},
    'draw-6': {'seed': 1},
    'draw-7': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
