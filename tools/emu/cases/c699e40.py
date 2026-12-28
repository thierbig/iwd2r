"""0x699E40 CScreenWorldMap::EngineDeactivated, in a made-up world (tools/emu/world.py).

4 sets; they reach all 13 basic blocks of the original.
0x699ECC is the je target behind the inlined KillCapture null-check on
m_pFocusedControl (CUIManager's first member, this+0x44): with a focused
control the block only runs as mid-TB fallthrough (never counts).
focus-null pins it NULL so the je is taken and the
m_pFocusedControl->KillFocus() virtual call is skipped on both sides.
"""
import world

CASE = world.case(0x699E40, 194, 'CScreenWorldMap', 'CScreenWorldMap::EngineDeactivated')

SETS = {
    'draw-0': {'seed': 6, 'set': {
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
    'draw-2': {'seed': 14, 'set': {
        'static CChitin::byte_8FB950': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'chitin.cNetwork.m_bIsHost': 1,
        'chitin.m_pEngineWorld.m_bPaused': 0,
    }},
    # 0x699ECC: je 0x699e3f target behind the inlined KillCapture check
    # mov eax,[esi+0x44]; test eax,eax; je 699ecc on m_pFocusedControl.
    'focus-null': {'seed': 0, 'set': {'this.m_cUIManager.m_pFocusedControl': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
