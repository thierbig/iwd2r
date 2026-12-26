"""0x663860 CScreenSinglePlayer::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 38 of the 44
basic blocks of the original.
No set reaches the assertion at 0x663889. No set reaches 0x6639E2
(CScreenSinglePlayer::DismissPopup), 0x6639E9, 0x6639F3, 0x663A1C
(CNetwork::CloseSession).
"""
import world

CASE = world.case(0x663860, 507, 'CScreenSinglePlayer', 'CScreenSinglePlayer::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 4, 'set': {'arg0': 0}},
    'draw-1': {'seed': 1, 'set': {'arg0': 0, 'this.m_nErrorState': 3}},
    'draw-2': {'seed': 9, 'set': {'arg0': 1}},
    'draw-3': {'seed': 1, 'set': {'arg0': 0}},
    'draw-4': {'seed': 20, 'set': {'arg0': 1}},
    'draw-5': {'seed': 0, 'set': {'arg0': 0, 'this.m_nErrorState': 2}},
    'draw-6': {'seed': 443, 'set': {'this.m_nErrorState': 3, 'arg0': 1}},
    'draw-7': {'seed': 23, 'set': {'arg0': 0}},
    'draw-8': {'seed': 27, 'set': {'arg0': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
