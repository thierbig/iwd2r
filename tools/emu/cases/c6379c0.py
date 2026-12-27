"""0x6379C0 CScreenJournal::OnErrorButtonClick, in a made-up world (tools/emu/world.py).

9 sets, found by the search in that module; they reach 25 of the 31
basic blocks of the original (28 with the two sets below).
pgame-null fires the assert at 0x637A15 (line 1731, pGame != NULL) on
both sides via chitin.m_pObjectGame: 0.
button3-state1 enters the state-1 default assert block at 0x637A89 /
0x637A90 (line 1760, nButton >= 3) via m_dwErrorState: 1 +
m_nNumErrorButtons: 4 + arg0: 3 (the count pin keeps arg0 inside the
1729 bounds assert; without it arg0=3 trips 1729 first).
Still missed: 0x637A03/0x637A2A/0x637A77/0x637AA6/0x637B0B -- dead
add esp,0x10 tails behind the noreturn UtilAssert 0x780c00 of the
1729/1731/1779/1760/1773 asserts.
"""
import world

CASE = world.case(0x6379C0, 389, 'CScreenJournal', 'CScreenJournal::OnErrorButtonClick')

SETS = {
    'draw-0': {'seed': 14, 'set': {'this.m_dwErrorState': 1}},
    'draw-1': {'seed': 9},
    'draw-2': {'seed': 12},
    'draw-3': {'seed': 776, 'set': {'this.m_dwErrorState': 1}},
    'draw-4': {'seed': 0},
    'draw-5': {'seed': 14},
    'draw-6': {'seed': 26},
    'draw-7': {'seed': 9, 'set': {'this.m_dwErrorState': 1, 'DismissPopup#0.ret': 1, 'RestParty#0.ret': 0}},
    'draw-8': {'seed': 9, 'set': {'DismissPopup#0.ret': 1}},
    'pgame-null': {'seed': 9, 'set': {'chitin.m_pObjectGame': 0, 'arg0': 0}},
    'button3-state1': {'seed': 9, 'set': {'this.m_dwErrorState': 1, 'this.m_nNumErrorButtons': 4, 'arg0': 3}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
