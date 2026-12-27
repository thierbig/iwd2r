"""0x663C90 CScreenSinglePlayer::StartSinglePlayer, in a made-up world (tools/emu/world.py).

9 sets: 4 draws from the search plus 3 assert-firing sets; they reach
25 of the 30 basic blocks of the original.
Asserts fired: 0x663CC6 (3021 GetPanel(0) NULL via
this+0x30.GetPanel(0x0): 0), 0x663D31 (3031 GetControl(25) NULL via
this+0x30.GetPanel(0x0).GetControl(0x19): 0 with
m_multiplayerSettings.m_bFirstConnected: 1), 0x663E07 (3042 GetControl(25)
NULL with m_bFirstConnected: 0 + m_bArbitrationLockAllowInput: 0 on a seed
whose nEngineState == 1). 0x663CF3 (3023 pSettings) is unreachable: the exe
computes pSettings as [pGame+0x1c54] + 0x1BB2 (embedded
m_multiplayerSettings, CInfGame.h:604) at 0x663ce3/0x663ce9, so even a
NULL pGame leaves edi=0x1BB2 nonzero; the four add-esp,0x10 tails
(0x663CDB, 0x663D08, 0x663D46, 0x663E1C) behind the noreturn assert
0x780C00 are dead.
"""
import world

CASE = world.case(0x663C90, 536, 'CScreenSinglePlayer', 'CScreenSinglePlayer::StartSinglePlayer')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 20},
    'draw-3': {'seed': 2},
    'panel-null': {'seed': 3, 'set': {'this+0x30.GetPanel(0x0)': 0}},
    'text1-null': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 1,
                                      'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
    'text2-s3': {'seed': 3, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0,
                                    'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockAllowInput': 0,
                                    'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
    'text2-s1': {'seed': 1, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0,
                                    'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockAllowInput': 0,
                                    'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
    'text2-s20': {'seed': 20, 'set': {'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 0,
                                      'chitin.m_pObjectGame.m_multiplayerSettings.m_bArbitrationLockAllowInput': 0,
                                      'this+0x30.GetPanel(0x0).GetControl(0x19)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
