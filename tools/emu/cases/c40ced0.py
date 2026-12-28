"""0x40CED0 CAIObjectType::sub_40CED0, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 27
basic blocks of the original.  draw-0 is the back-list arm; back-hit adds
a planted GetAllInRangeBack targets list (world.py answer() MFC plant) so
the first-target arm 40d017 runs: nId = the head node's id, not -1.
"""
import world

CASE = world.case(0x40CED0, 381, 'CAIObjectType', 'CAIObjectType::sub_40CED0', real=('CGameObject::GetPos',), pure=('CGameSprite->GetVisualRange',))

SETS = {
    'draw-0': {'seed': 13},
    'back-hit': {'seed': 13, 'set': {'GetAllInRangeBack#0.head': 1,
                                     'GetAllInRangeBack#0.count': 1,
                                     'GetAllInRangeBack#0.id': 0x2A}},
    'draw-1': {'seed': 25},
    'draw-2': {'seed': 0, 'set': {'arg0.m_pArea': 0}},
    'draw-3': {'seed': 34},
    'draw-4': {'seed': 0},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
