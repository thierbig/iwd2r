"""0x63DF50 CScreenLoad::ResetErrorPanel, in a made-up world (tools/emu/world.py).

5 sets, found by the search in that module; they reach 25 of the 34
basic blocks of the original.
draw-3 fires the m_nID!=1 assert (InfScreenLoad.cpp:2080) at 0x63DF7A on both
sides. No set reaches the stub-NULL asserts 0x63E016 / 0x63E07E
(CUIPanel::GetControl answers every id) or 0x63E09F (loop index bound is the
constant m_nNumErrorButtons==2, so >= 3 never happens). No set reaches the
dead tails 0x63DF90 / 0x63E02B / 0x63E093 / 0x63E0B5 after the noreturn
0x780C00, 0x63DF9F (only entered by the dead tail's jmp; the live path
fall-throughs from 0x63DF95 inside one TB, so it runs but never counts) or
0x63E109 (loop skip needs m_nNumErrorButtons <= 0, always 2).
"""
import world

CASE = world.case(0x63DF50, 501, 'CScreenLoad', 'CScreenLoad::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 1}},
    'draw-1': {'seed': 1, 'set': {'arg0.m_nID': 1}},
    'draw-2': {'seed': 2, 'set': {'arg0.m_nID': 1}},
    # m_nID != 1 hits the default arm: assert __FILE__ InfScreenLoad.cpp:2080
    # (0x820) at 0x63DF7A on the original, UTIL_ASSERT(FALSE) ours
    # (src/CScreenLoad.cpp:1286) - EQUAL(assert).
    'draw-3': {'seed': 0, 'set': {'arg0.m_nID': 2}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
