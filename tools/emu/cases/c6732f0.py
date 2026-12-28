"""0x6732F0 CScreenStore::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 30 of the 36
basic blocks of the original.  text-null nulls the text display
(arg 3) and btn-null the first loop button (arg 0, panel 10 so
m_nNumErrorButtons == 1), firing the assertions at 0x6733C7 and
0x673428 (EQUAL(assert)).  The 6 misses are structurally dead:
0x673335, 0x6733DC, 0x67343D and 0x67345F are the `add esp` tails
behind the noreturn UtilAssert calls, 0x673449 is the 8744 bounds
assert, unreachable because the loop caps nButton at
m_nNumErrorButtons <= 2 < CSCREENSTORE_ERROR_BUTTONS == 3, and
0x673449 is the 8744 bounds assert (loop caps at 2 < 3).  0x6734A6 is
CSound::~CSound at scope exit: entered by FALLTHROUGH from `pop ebx`
(0x6734A5), so the TB-start counter never fires on it -- it is provably
executed on every completing run (both sides' --one traces end with
CSound::~CSound), not dead.
"""
import world

CASE = world.case(0x6732F0, 498, 'CScreenStore', 'CScreenStore::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 11}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 10}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 11}},
    'draw-3': {'seed': 3, 'set': {'arg0.m_nID': 11}},
    'text-null': {'seed': 0, 'set': {'arg0.m_nID': 11, 'arg0.GetControl(0x3)': 0}},
    'btn-null': {'seed': 1, 'set': {'arg0.m_nID': 10, 'arg0.GetControl(0x0)': 0}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
