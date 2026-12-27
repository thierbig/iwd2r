"""0x62A2F0 CScreenInventory::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

10 sets, found by the search in that module; they reach 36 of the 41
basic blocks of the original.
pgame-null plants chitin.m_pObjectGame 0: both sides then take the
jne 0x62A31A miss into the UtilAssert(0x1067) at 0x62A31C.
No set reaches 0x62A331 (dead add esp,0x10 after the noreturn assert),
0x62A3AD (CScreenInventory::DismissPopup), 0x62A3B4 (CInfGame::RestParty),
0x62A3C9.
"""
import world

CASE = world.case(0x62A2F0, 422, 'CScreenInventory', 'CScreenInventory::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 255, 'set': {'this.m_nErrorState': 3}},
    'draw-1': {'seed': 0, 'set': {'this.m_nErrorState': 3, 'arg0': 0}},
    'draw-2': {'seed': 6},
    'draw-3': {'seed': 12},
    'draw-4': {'seed': 1, 'set': {'arg0': 0}},
    'draw-5': {'seed': 0, 'set': {'this.m_nErrorState': 3, 'arg0': 2}},
    'draw-6': {'seed': 26},
    'draw-7': {'seed': 0},
    'draw-8': {'seed': 1},
    'pgame-null': {'seed': 0,
                   'set': {'chitin.m_pObjectGame': 0, 'this.m_nErrorState': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
