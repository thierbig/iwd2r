"""0x663C90 CScreenSinglePlayer::StartSinglePlayer, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 22 of the 30
basic blocks of the original.
No set reaches the assertions at 0x663CC6, 0x663CF3, 0x663D31, 0x663E07.
"""
import world

CASE = world.case(0x663C90, 536, 'CScreenSinglePlayer', 'CScreenSinglePlayer::StartSinglePlayer')

SETS = {
    'draw-0': {'seed': 3},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 3, 'set': {
        'this+0x30.GetPanel(0x0).GetControl(0x19).m_rgbLabelColor': 0,
        'chitin.m_pObjectGame.m_multiplayerSettings.m_bFirstConnected': 1,
    }},
    'draw-3': {'seed': 2},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
