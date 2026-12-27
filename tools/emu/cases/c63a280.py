"""0x63A280 CScreenKeymaps::ResetErrorPanel, in a made-up world (tools/emu/world.py).

6 sets, found by the search in that module; they reach 27 of the 34
basic blocks of the original. dead: 0x63a2c0 0x63a35b 0x63a3c3 0x63a3e5 are add-esp blocks after the noreturn UtilAssert 0x780C00 (the machine stops there); 0x63a3cf is the 0<=nButton<3 assert, unreachable because the function itself stores m_nNumErrorButtons=2 at 0x63a2c5 so nButton only takes 0,1; 0x63a2cf 0x63a439 (CSound ctor/dtor bodies) execute on every run but are never Unicorn block entries (fallthrough inside one TB)
"""
import world

CASE = world.case(0x63A280, 501, 'CScreenKeymaps', 'CScreenKeymaps::ResetErrorPanel')

SETS = {
    'draw-0': {'seed': 0, 'set': {'arg0.m_nID': 1}, 'fix': {}},
    'draw-1': {'seed': 3, 'set': {'arg0.m_nID': 2}, 'fix': {}},
    'draw-2': {'seed': 3, 'set': {'arg0.GetControl(0x0)': 0}, 'fix': {}},
    'draw-3': {'seed': 3, 'set': {'arg0.GetControl(0x2)': 0}, 'fix': {}},
    'draw-4': {'seed': 0, 'set': {'arg0.m_nID': 1}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
    'draw-5': {'seed': 1, 'set': {'arg0.m_nID': 1}, 'fix': {'chitin.m_pObjectGame': 'CInfGame*'}},
}


def build(side, inp, pe, addrs, ctx):
    return world.build(CASE, side, inp, pe, addrs, ctx)
