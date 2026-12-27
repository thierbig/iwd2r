"""0x664010 CScreenSinglePlayer::UpdatePartySelectionPanel, in a made-up world (tools/emu/world.py).

7 sets; they reach 45 of the 48 basic blocks of the original.  The
assertions at 0x66415B (__LINE__ 3334, pScroll), 0x664183 (__LINE__ 5392,
pSinglePlayer) and 0x6641D3 (__LINE__ 3341, pTextHelp) fire as
EQUAL(assert).  Unreached: 0x664170, 0x664198, 0x6641E8, the dead
add esp,0x10 tails behind the noreturn UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x664010, 686, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdatePartySelectionPanel')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 4},
    'draw-2': {'seed': 109},
    # __LINE__: 3334 UTIL_ASSERT(pScroll != NULL), pScroll = GetControl(8).
    'assert-3334': {'seed': 1, 'set': {'this+0x30.GetPanel(0xa).GetControl(0x8)': 0}},
    # __LINE__: 5392 UTIL_ASSERT(pSinglePlayer != NULL) inside the exe-inlined
    # UpdateScrollBar (g_pBaldurChitin->m_pEngineSinglePlayer, chitin+0x1C94).
    'assert-5392': {'seed': 1, 'set': {'chitin.m_pEngineSinglePlayer': 0}},
    # __LINE__: 3341 UTIL_ASSERT(pTextHelp != NULL), pTextHelp = GetControl(6);
    # needs a selected slot (m_nParty == nSlot, ini entry found) so that
    # v1 != dword_8B4828.
    'assert-3341': {'seed': 1, 'set': {
        'this.m_nParty': 0,
        'GetPrivateProfileStringA#0.ret': 5,
        'GetPrivateProfileStringA#1.ret': 5,
        'GetPrivateProfileStringA#2.ret': 5,
        'GetPrivateProfileStringA#3.ret': 5,
        'GetPrivateProfileStringA#4.ret': 5,
        'GetPrivateProfileStringA#5.ret': 5,
        'this+0x30.GetPanel(0xa).GetControl(0x6)': 0,
    }},
    # v1 == dword_8B4828: the help-text block is skipped and the tail at
    # 0x6642A0 (InvalidateRect) runs.  Seed 3 draws the selected slot
    # (m_nParty == nSlot) with m_nTopParty = -1, the static's own initial
    # value, so v1 = m_nTopParty + nSlot equals dword_8B4828.
    'help-equal': {'seed': 3, 'set': {
        'this.m_nParty': 0,
        'this.m_nTopParty': -1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
