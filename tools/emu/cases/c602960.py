"""0x602960 CUIControlButtonConnectionQuitGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

4 sets, found by the search in that module; they reach 15 of the 16
basic blocks of the original.
'pconn-null' plants chitin.m_pEngineConnection = 0 so the
pConnection != NULL assertion at 0x602989 fires on both sides.
The last unreached block is the dead add esp,0x10 tail 0x60299e
behind the noreturn UtilAssert 0x780C00, undrivable by design.
"""
import world

CASE = world.case(0x602960, 296, 'CUIControlButtonConnectionQuitGame', 'CUIControlButtonConnectionQuitGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'pconn-null': {'seed': 1, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
