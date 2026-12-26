"""0x5BAD70 CInfGame::SwapItemPersonalInventory, in a made-up world (tools/emu/world.py).

17 sets, found by the search in that module; they reach 153 of the 172
basic blocks of the original.
"""
import world

CASE = world.case(0x5BAD70, 2186, 'CInfGame', 'CInfGame::SwapItemPersonalInventory', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable'), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
    }},
    'draw-1': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
        'AddItemToBag#0.ret': 11,
    }},
    'draw-2': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 2,
        'arg1.0x0': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'arg4': 1,
    }},
    'draw-3': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_equipment.m_items[21]': 0,
        'GetDeny#0.out2.m_equipment.m_items[22].cResRef': b'NONE',
    }},
    'draw-4': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 7,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'GetUsageCount#16.ret': 65537,
    }},
    'draw-5': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
    }},
    'draw-6': {'seed': 3, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.ret': 0,
        'GetDeny#0.out2.m_equipment.m_items[22].cResRef': b'NONE',
    }},
    'draw-7': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 8,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
    }},
    'draw-8': {'seed': 34, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-9': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'chitin.cNetwork.m_nServiceProvider': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
        'arg4': 1,
        'GetUsageCount#16.ret': 1,
    }},
    'draw-10': {'seed': 5, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-11': {'seed': 3, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-12': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetItemType()': 58,
        'AddItemToBag#0.ret': 0,
    }},
    'draw-13': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 2,
        'arg1.0x0': 0,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
    }},
    'draw-14': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetUsageCount#8.ret': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].m_flags': 3,
        'GetDeny#0.out2.m_equipment.m_items[20].GetMaxStackable()': 2,
        'GetDeny#0.out2.m_equipment.m_items[20].cResRef': b'',
    }},
    'draw-15': {'seed': 34, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'GetUsageCount#8.ret': 3}},
    'draw-16': {'seed': 34, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetDeny#0.out2.m_equipment.m_items[19]': 0,
        'GetUsageCount#7.ret': 3,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
