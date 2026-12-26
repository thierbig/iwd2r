"""0x662170 CScreenSinglePlayer::UpdateMainPanelCharacter, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 94 of the 109
basic blocks of the original.
No set reaches the assertions at 0x6621E5, 0x66221A, 0x662240, 0x662707. No set
reaches 0x662535 (CBaldurEngine::FetchString), 0x662544, 0x662556, 0x66256C
(CBaldurEngine::FetchString), 0x66257B, 0x66258D.
One draw left out: ours stores an empty name over an empty name in the
creature (GetName).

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
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
