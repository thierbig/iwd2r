"""0x47D850 CGameContainer::CompressTime, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 99 of the 117
basic blocks of the original.
"""
import world

CASE = world.case(0x47D850, 1848, 'CGameContainer', 'CGameContainer::CompressTime', real=('CGameObject::GetPos', 'CGameObject::GetAIType'), clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_lstItems.n2.data.GetItemType()': 58,
        'SetResRef#1.type.count': 4,
        'SetResRef#1.rows.count': 1,
        'tack.GetFlagsFile()': 1,
    }},
    'draw-1': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_drawPoly': 4294967295,
        'this.m_lstItems.n2.data.GetItemType()': 58,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'CStore#0.type.count': 4,
        'CStore#0.rows.count': 1,
        'tack.GetFlagsFile()': 1,
    }},
    'draw-2': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_lstItems.n2.data.GetItemType()': 58,
        'chitin.cNetwork.m_bIsHost': 1,
    }},
    'draw-3': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_lstItems.n0.data': 0,
    }},
    'draw-4': {'seed': 40, 'set': {
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
    }},
    'draw-5': {'seed': 563, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
    }},
    'draw-6': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_lstItems.n2.data.GetItemType()': 58,
        'SetResRef#1.type.count': 4,
        'SetResRef#1.rows.count': 1,
    }},
    'draw-7': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_drawPoly': 4294967295,
        'this.m_lstItems.n2.data.GetItemType()': 58,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'CStore#0.type.count': 4,
        'CStore#0.rows.count': 1,
    }},
    'draw-8': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
    }},
    'draw-9': {'seed': 19, 'set': {
        'this.m_containerType': 4,
        'DemandResourceFromServer#0.ret': 1,
        'DemandResourceFromServer#1.ret': 1,
        'DemandResourceFromServer#2.ret': 1,
        'this.m_lstItems.count': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
