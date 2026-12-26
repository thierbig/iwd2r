"""0x40CED0 CAIObjectType::sub_40CED0, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 26 of the 27
basic blocks of the original.
"""
import world

CASE = world.case(0x40CED0, 381, 'CAIObjectType', 'CAIObjectType::sub_40CED0', real=('CGameObject::GetPos',), pure=('CGameSprite->GetVisualRange',))

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 25},
    'draw-2': {'seed': 0, 'set': {'arg0.m_pArea': 0}},
    'draw-3': {'seed': 34},
    'draw-4': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
