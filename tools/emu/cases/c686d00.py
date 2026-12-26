"""0x686D00 CScreenWorld::EngineDeactivated, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 17 of the 17
basic blocks of the original.
Every block is reached.

Without the fix (commit 32ee123ff) the set draw-0 differs.
"""
import world

CASE = world.case(0x686D00, 210, 'CScreenWorld', 'CScreenWorld::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 4, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 1,
        'this.m_bPaused': 0,
    }},
    'draw-1': {'seed': 2, 'set': {
        'static CChitin::byte_8FB950': 0,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 1,
    }},
    'draw-2': {'seed': 5, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-3': {'seed': 0, 'set': {
        'static CChitin::byte_8FB950': 0,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
        'this.m_cUIManager.m_pFocusedControl': 0,
    }},
    'draw-4': {'seed': 11, 'set': {
        'static CChitin::byte_8FB950': 0,
        'chitin.cNetwork.m_bConnectionEstablished': 0,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 1,
    }},
    'draw-5': {'seed': 18, 'set': {
        'static CChitin::byte_8FB950': 0,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
