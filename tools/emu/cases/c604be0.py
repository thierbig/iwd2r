"""0x604BE0 CUIControlButtonConnectionCreateGameNewGame::OnLButtonClick, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 7 of the 8
basic blocks of the original.
'pconn-null' plants chitin.m_pEngineConnection = 0 so the
pConnection != NULL assertion at 0x604BF0 fires on both sides.
The last unreached block is the dead add esp,0x10 tail 0x604C05
behind the noreturn UtilAssert 0x780C00, undrivable by design.
"""
import world

CASE = world.case(0x604BE0, 74, 'CUIControlButtonConnectionCreateGameNewGame', 'CUIControlButtonConnectionCreateGameNewGame::OnLButtonClick')

SETS = {
    'draw-0': {'seed': 0},
    'draw-1': {'seed': 1},
    'draw-2': {'seed': 2},
    'draw-3': {'seed': 3},
    'pconn-null': {'seed': 1, 'set': {'chitin.m_pEngineConnection': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
