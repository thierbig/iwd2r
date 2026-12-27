"""0x5C3790 CInfGame::ChangeBiography, in a made-up world (tools/emu/world.py).

7 sets: the 5 found by the search in that module, plus two steered by hand —
popup-refresh reaches the biography-popup refresh tail (0x5c3a3e..0x5c3a6d):
the active engine is the character screen itself (chitin.pActiveEngine and
chitin.m_pEngineCharacter plant the same placed CScreenCharacter, so the exe's
raw compare at 0x5c3a36 holds; ours' GetActiveEngine reads its own field),
GetSessionOpen#1 pins TRUE to match the planted
chitin.cNetwork.m_bConnectionEstablished byte the exe reads inline at
0x5c3a27 (ours' out-of-line CNetwork::GetSessionOpen 0x452B50 is a stub), and
GetSessionOpen#0 pins FALSE so the set skips the multiplayer prelude like the
draw sets do. GetTopPopup is stubbed (the name matches the REAL regex, so it
would run real and the ret pins would not bind otherwise) and returns the
same planted CUIPanel for both calls — the exe calls it twice (0x5C3A40 for
the NULL check, 0x5C3A4B again for the m_nID read; ours cached it in a local
and called it once, a stub-call DIFF until the double-call fix in
CInfGame.cpp), and #1's panel carries m_nID 12 (panel id 12 = the biography
popup, compared at 0x5c3a53); the final manager/panel/control callees are
labeled stubs. create-char reaches the fixed-id-out-of-range gate at
0x5c395e: arg0 (nFixedPartyId) is 6 so m_characters is not indexed, and
chitin.pActiveEngine and chitin.m_pEngineCreateChar plant the same placed
CScreenCreateChar whose m_nGameSprite (field 0x4E2) supplies nId. Together
they reach 51 of the 54 basic blocks of the original; the 3 misses
(0x5c3a58 0x5c3a66 0x5c3a6d, the GetManager/GetPanel/GetControl chain of the
tail) demonstrably execute in popup-refresh — the stub call trace records
all three calls on both sides — but never fire UC_HOOK_BLOCK: mid-TB
fall-through entries, the known counter blind spot, not unreached code.
"""
import world

CASE = world.case(0x5C3790, 902, 'CInfGame', 'CInfGame::ChangeBiography',
                  stub=('CScreenCharacter::GetTopPopup',))

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 5},
    'draw-2': {'seed': 0},
    'draw-3': {'seed': 25},
    'draw-4': {'seed': 8},
    'popup-refresh': {'seed': 41, 'set': {
        'chitin.pActiveEngine': '&scr:CScreenCharacter',
        'chitin.m_pEngineCharacter': '&scr:CScreenCharacter',
        'GetSessionOpen#0.ret': 0,
        'GetSessionOpen#1.ret': 1,
        'chitin.cNetwork.m_bConnectionEstablished': 1,
        'GetTopPopup#0.ret': '&pan:CUIPanel',
        'GetTopPopup#1.ret': '&pan:CUIPanel',
        'GetTopPopup#1.ret.m_nID': 12,
    }},
    'create-char': {'seed': 43, 'set': {
        'arg0': 6,
        'chitin.pActiveEngine': '&cc:CScreenCreateChar',
        'chitin.m_pEngineCreateChar': '&cc:CScreenCreateChar',
        'cc.m_nGameSprite': 2,
        'GetSessionOpen#0.ret': 0,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
