"""0x5D6BC0 CScreenCharacter::EngineDeactivated, in a made-up world (tools/emu/world.py).

3 sets, found by the search in that module; they reach 13 of the 15
basic blocks of the original.
0x5D6C50 and 0x5D6C57 never COUNT, but they provably EXECUTE in every
set: the placed screen's seed already holds a non-NULL
m_cUIManager.m_pFocusedControl, so the inlined KillCapture tail
(virtual KillFocus call at 0x5D6C46, m_pFocusedControl=NULL at
0x5D6C49, field_1B8=FALSE at 0x5D6C50, ret at 0x5D6C57) runs as
mid-TB fallthrough after the call returns, and the block counter
fires only at TB starts. --one traces show, on both sides, the
KillFocus callee and changed this+0x44 (NULL store) and this+0x1B8
(FALSE store) in draw-0 as well.
"""
import world

CASE = world.case(0x5D6BC0, 153, 'CScreenCharacter', 'CScreenCharacter::EngineDeactivated')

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
    'draw-2': {'seed': 12, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
