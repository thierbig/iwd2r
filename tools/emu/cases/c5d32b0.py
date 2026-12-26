"""0x5D32B0 CScreenChapter::EngineDeactivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 14
basic blocks of the original.
No set reaches 0x5D333A (CSoundMixer::StopMusic).
"""
import world

CASE = world.case(0x5D32B0, 158, 'CScreenChapter', 'CScreenChapter::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 0, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-1': {'seed': 10, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    'draw-2': {'seed': 20, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
