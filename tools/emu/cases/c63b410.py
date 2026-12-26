"""0x63B410 CScreenLoad::EngineActivated, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 18 of the 18
basic blocks of the original.
Every block is reached.
"""
import world

CASE = world.case(0x63B410, 233, 'CScreenLoad', 'CScreenLoad::EngineActivated')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-1': {'seed': 13, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 0,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-2': {'seed': 14, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-3': {'seed': 20, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
