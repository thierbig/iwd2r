"""0x5BAD70 CInfGame::SwapItemPersonalInventory, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 72 of the 172
basic blocks of the original. the counts of the two stacks are read in the other order; the network request is left out
"""
import world

CASE = world.case(0x5BAD70, 2186, 'CInfGame', 'CInfGame::SwapItemPersonalInventory', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 34, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-1': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_equipment.m_items[21]': 0,
    }},
    'draw-2': {'seed': 3, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'GetDeny#0.ret': 0}},
    'draw-3': {'seed': 5, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-4': {'seed': 3, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-5': {'seed': 34, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-6': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[20]': 0,
    }},
    'draw-7': {'seed': 0, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-8': {'seed': 1, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
