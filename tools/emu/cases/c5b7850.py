"""0x5B7850 CInfGame::SwapItemGround, in a made-up world (tools/emu/world.py).

8 sets, found by the search in that module; they reach 58 of the 123
basic blocks of the original. the stack counts are read in another order; the network request is left out
"""
import world

CASE = world.case(0x5B7850, 1949, 'CInfGame', 'CInfGame::SwapItemGround', real=('CGameObject::GetPos', 'CGameObject::GetObjectType', 'CGameObject::GetAIType', 'CGameSprite::GetVisibleTerrainTable', 'CGameSprite::GetTerrainTable', 'CItem::operator='), skip=('CItem::GetUsageCount',), self='chitin.m_pObjectGame', clean=True)

SETS = {
    'draw-0': {'seed': 0, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-1': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'arg2.0x0': 0, 'arg4': 1}},
    'draw-2': {'seed': 4, 'set': {
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'arg2.0x0': 0,
        'arg4': 1,
        'GetUsageCount#0.ret': 2,
    }},
    'draw-3': {'seed': 1, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-4': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-5': {'seed': 4, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0, 'arg2.0x0': 0}},
    'draw-6': {'seed': 8, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
    'draw-7': {'seed': 9, 'set': {'chitin.cNetwork.m_bConnectionEstablished': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
