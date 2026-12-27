"""0x662170 CScreenSinglePlayer::UpdateMainPanelCharacter, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module plus draw-9; they reach 99 of the
109 basic blocks of the original. draw-9 pins bSlotLoading (GetCharacterStatus
== CHARSTATUS_CHARACTER and GetCharacterSlot == INVALID_INDEX) and opens
0x6622F1 and the FetchString(10265) loading arm 0x662535/0x662544/0x662556.
No set reaches the assertions at 0x6621E5, 0x66221A, 0x662240, 0x662707, nor
the dead add-esp tails after noreturn UtilAssert 0x780C00 (0x6621D8, 0x6621FA,
0x66222F, 0x662255, 0x66271C), nor 0x662410.
One draw left out: ours stores an empty name over an empty name in the
creature (GetName) — sweep seeds 23/34 plant m_name != -1 only on ours
(fixture draw; GetName's own case c71f760 runs 4 EQUAL).

Without the fix (commit 9d4cfd35d) the sets draw-0, draw-2, draw-3, draw-4,
draw-7, draw-8 differ.
"""
import world

CASE = world.case(0x662170, 1610, 'CScreenSinglePlayer', 'CScreenSinglePlayer::UpdateMainPanelCharacter', real=('CGameSprite::GetName', 'CBaldurEngine::FetchString'))

SETS = {
    'draw-0': {'seed': 13},
    'draw-1': {'seed': 103, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0}},
    'draw-2': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0}},
    'draw-3': {'seed': 0},
    'draw-4': {'seed': 9},
    'draw-5': {'seed': 2},
    'draw-6': {'seed': 267, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0}},
    'draw-7': {'seed': 1, 'set': {
        'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0,
        'arg1': 1,
        'CUIControlButton->SetActive#0.ret': 1,
    }},
    'draw-8': {'seed': 10},
    'draw-9': {'seed': 7, 'set': {
        'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0,
        'GetCharacterSlot#0.ret': -1,
        'GetCharacterStatus#2.ret': 1,
    }},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
