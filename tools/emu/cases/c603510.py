"""0x603510 CUIControlButtonConnectionJoinGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets; the four search draws reach 11 of the 13 basic blocks of the
original. 'pconn-null' plants chitin.m_pEngineConnection = 0 and drives the
pConnection-null assert at 0x60353b (both sides terminate in assert()); the
last miss is the dead `add esp,0x10` tail 0x603550 behind the noreturn
UtilAssert 0x780C00.
"""
import world

CASE = world.case(0x603510, 296, 'CUIControlButtonConnectionJoinGame', 'CUIControlButtonConnectionJoinGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 1},
    'draw-1': {'seed': 0},
    'draw-2': {'seed': 5},
    'draw-3': {'seed': 7},
    'pconn-null': {'seed': 1, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
