"""0x5B7850 CInfGame::SwapItemGround, in a made-up world (tools/emu/world.py).

12 sets, found by the search in that module; they reach 113 of the 123
basic blocks of the original.
"""
import world

CASE = world.case(0x5B7850, 1949, 'CInfGame', 'CInfGame::SwapItemGround', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CItem::operator='), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True, range={'\\.m_visibleArea$': (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11), '\\.m_nCharacters$': (0, 1, 2, 3, 4, 5, 6)})

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'',
        'arg4': 1,
        'GetUsageCount#4.ret': 65537,
        'GetUsageCount#2.ret': 1,
    }},
    'draw-1': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'MISC07',
    }},
    'draw-2': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'arg2.0x0': 0, 'arg4': 1}},
    'draw-3': {'seed': 0, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-4': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'',
        'arg4': 1,
        'GetUsageCount#4.ret': 65537,
        'GetUsageCount#2.ret': 1,
        'GetUsageCount#0.ret': 4294967293,
    }},
    'draw-5': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'arg2.0x0': 0,
        'arg4': 1,
        'GetUsageCount#0.ret': 2,
    }},
    'draw-6': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'',
        'arg4': 1,
        'GetUsageCount#2.ret': 1,
    }},
    'draw-7': {'seed': 1, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-8': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'arg2.0x0': 0}},
    'draw-9': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'GetItem#0.ret.cResRef': b'',
    }},
    'draw-10': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'arg2.0x0': 0,
        'arg4': 1,
        '~CItem#0.ret': 256,
        'SetResRef#0.ret': 2,
    }},
    'draw-11': {'seed': 0, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'arg2.0x0': 0,
        'arg4': 255,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
